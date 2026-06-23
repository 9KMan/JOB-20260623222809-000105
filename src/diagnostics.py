python
// src/diagnostics.py
"""Run RabbitMQ diagnostics (cluster, queues, memory, consumers, exchanges, permissions)."""
import logging
import time
from typing import Any, Callable, Dict, List, Optional

import pika
import requests
from requests.auth import HTTPBasicAuth

logger = logging.getLogger(__name__)


def _create_pika_connection(config: Dict[str, Any], max_retries: int = 3) -> Optional[pika.BlockingConnection]:
    """Create a RabbitMQ AMQP connection with retry/backoff.

    Args:
        config: Configuration dictionary with rabbitmq settings.
        max_retries: Maximum number of connection attempts.

    Returns:
        BlockingConnection instance or None if all retries fail.
    """
    rabbitmq_config = config.get("rabbitmq", {})
    host = rabbitmq_config.get("host", "localhost")
    port = int(rabbitmq_config.get("port", 5672))
    username = rabbitmq_config.get("username", "guest")
    password = rabbitmq_config.get("password", "guest")
    vhost = rabbitmq_config.get("vhost", "/")

    credentials = pika.PlainCredentials(username, password)
    parameters = pika.ConnectionParameters(
        host=host,
        port=port,
        virtual_host=vhost,
        credentials=credentials,
        connection_attempts=max_retries,
        retry_delay=1,
        socket_timeout=5,
    )

    for attempt in range(max_retries):
        try:
            return pika.BlockingConnection(parameters)
        except pika.exceptions.AMQPConnectionError as e:
            logger.warning("Connection attempt %d failed: %s", attempt + 1, e)
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
    return None


def _get_mgmt_api_session(config: Dict[str, Any]) -> Optional[requests.Session]:
    """Create an authenticated requests session for RabbitMQ Management API.

    Args:
        config: Configuration dictionary with rabbitmq settings.

    Returns:
        Authenticated requests.Session or None if setup fails.
    """
    rabbitmq_config = config.get("rabbitmq", {})
    mgmt_url = rabbitmq_config.get("management_url", "http://localhost:15672")
    username = rabbitmq_config.get("username", "guest")
    password = rabbitmq_config.get("password", "guest")

    session = requests.Session()
    session.auth = HTTPBasicAuth(username, password)
    session.headers.update({"Content-Type": "application/json"})

    try:
        response = session.get(f"{mgmt_url}/api/overview", timeout=10)
        if response.status_code == 200:
            return session
        else:
            logger.error("Failed to authenticate to Management API: %s", response.status_code)
    except requests.RequestException as e:
        logger.error("Failed to connect to Management API: %s", e)
    return None


def check_cluster_health(client: requests.Session, config: Dict[str, Any]) -> Dict[str, Any]:
    """Check RabbitMQ cluster health status.

    Args:
        client: Authenticated requests session for Management API.
        config: Configuration dictionary.

    Returns:
        Result dictionary with name, status, details, and message.
    """
    try:
        mgmt_url = config.get("rabbitmq", {}).get("management_url", "http://localhost:15672")
        response = client.get(f"{mgmt_url}/api/overview")
        response.raise_for_status()
        data = response.json()

        cluster_name = data.get("cluster_name", "unknown")
        erlang_version = data.get("erlang_version", "unknown")
        rabbitmq_version = data.get("rabbitmq_version", "unknown")

        extensions_response = client.get(f"{mgmt_url}/api/extensions")
        extensions_count = 0
        if extensions_response.status_code == 200:
            extensions_count = len(extensions_response.json())

        return {
            "name": "Cluster Health",
            "status": "healthy",
            "details": {
                "cluster_name": cluster_name,
                "rabbitmq_version": rabbitmq_version,
                "erlang_version": erlang_version,
                "management_extensions": extensions_count,
            },
            "message": f"Cluster '{cluster_name}' is operational",
        }
    except requests.RequestException as e:
        return {
            "name": "Cluster Health",
            "status": "unknown",
            "details": {"error": str(e)},
            "message": f"Failed to check cluster health: {e}",
        }


def check_queue_stats(client: requests.Session, config: Dict[str, Any]) -> Dict[str, Any]:
    """Check queue statistics and depths.

    Args:
        client: Authenticated requests session for Management API.
        config: Configuration dictionary with thresholds.

    Returns:
        Result dictionary with name, status, details, and message.
    """
    try:
        thresholds = config.get("thresholds", {})
        warning_depth = thresholds.get("queue_depth_warning", 1000)
        critical_depth = thresholds.get("queue_depth_critical", 10000)

        mgmt_url = config.get("rabbitmq", {}).get("management_url", "http://localhost:15672")
        response = client.get(f"{mgmt_url}/api/queues")
        response.raise_for_status()
        queues = response.json()

        queue_details = []
        critical_queues = []
        warning_queues = []
        total_messages = 0

        for queue in queues:
            name = queue.get("name", "unknown")
            vhost = queue.get("vhost", "/")
            messages = queue.get("messages", 0)
            consumers = queue.get("consumers", 0)
            memory = queue.get("memory", 0)

            total_messages += messages

            if messages >= critical_depth:
                critical_queues.append(f"{vhost}/{name}")
            elif messages >= warning_depth:
                warning_queues.append(f"{vhost}/{name}")

            queue_details.append(
                {
                    "name": f"{vhost}/{name}",
                    "messages": messages,
                    "consumers": consumers,
                    "memory_bytes": memory,
                }
            )

        if critical_queues:
            status = "critical"
            message = f"{len(critical_queues)} queue(s) with critical depth"
        elif warning_queues:
            status = "warning"
            message = f"{len(warning_queues)} queue(s) with elevated depth"
        else:
            status = "healthy"
            message = f"All queues within thresholds. Total messages: {total_messages}"

        return {
            "name": "Queue Statistics",
            "status": status,
            "details": {
                "total_queues": len(queues),
                "total_messages": total_messages,
                "critical_queues": critical_queues,
                "warning_queues": warning_queues,
                "threshold_warning": warning_depth,
                "threshold_critical": critical_depth,
            },
            "message": message,
        }
    except requests.RequestException as e:
        return {
            "name": "Queue Statistics",
            "status": "unknown",
            "details": {"error": str(e)},
            "message": f"Failed to check queue stats: {e}",
        }


def check_memory_usage(client: requests.Session, config: Dict[str, Any]) -> Dict[str, Any]:
    """Check RabbitMQ memory usage.

    Args:
        client: Authenticated requests session for Management API.
        config: Configuration dictionary with thresholds.

    Returns:
        Result dictionary with name, status, details, and message.
    """
    try:
        thresholds = config.get("thresholds", {})
        warning_pct = thresholds.get("memory_warning_pct", 70)
        critical_pct = thresholds.get("memory_critical_pct", 90)

        mgmt_url = config.get("rabbitmq", {}).get("management_url", "http://localhost:15672")
        response = client.get(f"{mgmt_url}/api/memory")
        response.raise_for_status()
        memory_data = response.json()

        memory_info = memory_data.get("memory", {})
        used_bytes = memory_info.get("used", 0)
        allocated_bytes = memory_info.get("allocated", 0)

        usage_ratio = (used_bytes / allocated_bytes * 100) if allocated_bytes > 0 else 0

        breakdown = {}
        if "breakdown" in memory_info:
            for item in memory_info["breakdown"]:
                breakdown[item.get("name", "unknown")] = item.get("bytes", 0)

        if usage_ratio >= critical_pct:
            status = "critical"
            message = f"Memory usage at {usage_ratio:.1f}% - critical threshold"
        elif usage_ratio >= warning_pct:
            status = "warning"
            message = f"Memory usage at {usage_ratio:.1f}% - warning threshold"
        else:
            status = "healthy"
            message = f"Memory usage at {usage_ratio:.1f}% - within limits"

        return {
            "name": "Memory Usage",
            "status": status,
            "details": {
                "used_bytes": used_bytes,
                "allocated_bytes": allocated_bytes,
                "usage_percent": round(usage_ratio, 2),
                "threshold_warning_pct": warning_pct,
                "threshold_critical_pct": critical_pct,
                "breakdown": breakdown,
            },
            "message": message,
        }
    except requests.RequestException as e:
        return {
            "name": "Memory Usage",
            "status": "unknown",
            "details": {"error": str(e)},
            "message": f"Failed to check memory usage: {e}",
        }


def check_consumer_analysis(client: requests.Session, config: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze consumer activity across queues.

    Args:
        client: Authenticated requests session for Management API.
        config: Configuration dictionary.

    Returns:
        Result dictionary with name, status, details, and message.
    """
    try:
        mgmt_url = config.get("rabbitmq", {}).get("management_url", "http://localhost:15672")
        response = client.get(f"{mgmt_url}/api/queues")
        response.raise_for_status()
        queues = response.json()

        no_consumer_queues = []
        low_consumer_queues = []
        total_consumers = 0

        for queue in queues:
            name = queue.get("name", "unknown")
            vhost = queue.get("vhost", "/")
            consumers = queue.get("consumers", 0)
            messages = queue.get("messages", 0)

            total_consumers += consumers

            if consumers == 0 and messages > 0:
                no_consumer_queues.append(f"{vhost}/{name}")
            elif consumers < 2 and messages > 100:
                low_consumer_queues.append(f"{vhost}/{name}")

        if no_consumer_queues:
            status = "critical"
            message = f"{len(no_consumer_queues)} queue(s) have messages but no consumers"
        elif low_consumer_queues:
            status = "warning"
            message = f"{len(low_consumer_queues)} queue(s) have low consumer count"
        else:
            status = "healthy"
            message = f"All queues have adequate consumers. Total consumers: {total_consumers}"

        return {
            "name": "Consumer Analysis",
            "status": status,
            "details": {
                "total_consumers": total_consumers,
                "queues_with_no_consumers": len(no_consumer_queues),
                "queues_with_low_consumers": len(low_consumer_queues),
                "no_consumer_queues": no_consumer_queues[:20],
                "low_consumer_queues": low_consumer_queues[:20],
            },
            "message": message,
        }
    except requests.RequestException as e:
        return {
            "name": "Consumer Analysis",
            "status": "unknown",
            "details": {"error": str(e)},
            "message": f"Failed to analyze consumers: {e}",
        }


def check_exchange_routing(client: requests.Session, config: Dict[str, Any]) -> Dict[str, Any]:
    """Check exchange bindings and routing configuration.

    Args:
        client: Authenticated requests session for Management API.
        config: Configuration dictionary.

    Returns:
        Result dictionary with name, status, details, and message.
    """
    try:
        mgmt_url = config.get("rabbitmq", {}).get("management_url", "http://localhost:15672")

        exchanges_response = client.get(f"{mgmt_url}/api/exchanges")
        exchanges_response.raise_for_status()
        exchanges = exchanges_response.json()

        bindings_response = client.get(f"{mgmt_url}/api/bindings")
        bindings_response.raise_for_status()
        bindings = bindings_response.json()

        exchange_names = {f"{ex.get('vhost', '/')}/{ex.get('name', '')}" for ex in exchanges}
        bound_exchanges = {f"{b.get('vhost', '/')}/{b.get('exchange', '')}" for b in bindings if b.get("exchange")}

        exchanges_without_bindings = []
        for ex in exchanges:
            ex_name = f"{ex.get('vhost', '/')}/{ex.get('name', '')}"
            is_internal = ex.get("internal", False)
            if ex_name not in bound_exchanges and not is_internal and ex.get("name") != "":
                exchanges_without_bindings.append(ex_name)

        dead_letter_exchanges = [ex for ex in exchanges if ex.get("name", "").endswith(".dlx")]

        if len(exchanges_without_bindings) > len(exchanges) * 0.3:
            status = "warning"
            message = f"{len(exchanges_without_bindings)} exchanges have no bindings"
        else:
            status = "healthy"
            message = "Exchange routing configuration is valid"

        return {
            "name": "Exchange Routing",
            "status": status,
            "details": {
                "total_exchanges": len(exchanges),
                "total_bindings": len(bindings),
                "exchanges_without_bindings": len(exchanges_without_bindings),
                "dead_letter_exchanges": len(dead_letter_exchanges),
                "unbound_exchange_names": exchanges_without_bindings[:20],
            },
            "message": message,
        }
    except requests.RequestException as e:
        return {
            "name": "Exchange Routing",
            "status": "unknown",
            "details": {"error": str(e)},
            "message": f"Failed to check exchange routing: {e}",
        }


def check_permissions_audit(client: requests.Session, config: Dict[str, Any]) -> Dict[str, Any]:
    """Audit user permissions and access controls.

    Args:
        client: Authenticated requests session for Management API.
        config: Configuration dictionary.

    Returns:
        Result dictionary with name, status, details, and message.
    """
    try:
        mgmt_url = config.get("rabbitmq", {}).get("management_url", "http://localhost:15672")
        response = client.get(f"{mgmt_url}/api/users")
        response.raise_for_status()
        users = response.json()

        permission_issues = []
        admin_users = []
        guest_users = []

        for user in users:
            username = user.get("name", "unknown")
            tags = user.get("tags", "")

            if "administrator" in tags:
                admin_users.append(username)

            if username == "guest":
                guest_users.append(username)

            perms = user.get("permissions", {})
            configure = perms.get("configure", "")
            write = perms.get("write", "")
            read = perms.get("read", "")

            if configure == ".*" and write == ".*" and read == ".*":
                permission_issues.append(f"{username} has full permissions")

        if len(permission_issues) > 2:
            status = "warning"
            message = f"{len(permission_issues)} users have broad permissions"
        elif len(admin_users) > 5:
            status = "warning"
            message = f"High number of admin users: {len(admin_users)}"
        else:
            status = "healthy"
            message = "User permissions are appropriately configured"

        return {
            "name": "Permissions Audit",
            "status": status,
            "details": {
                "total_users": len(users),
                "administrator_users": admin_users,
                "admin_count": len(admin_users),
                "guest_accounts": guest_users,
                "permission_issues": permission_issues,
            },
            "message": message,
        }
    except requests.RequestException as e:
        return {
            "name": "Permissions Audit",
            "status": "unknown",
            "details": {"error": str(e)},
            "message": f"Failed to audit permissions: {e}",
        }


_CHECK_FUNCTIONS: Dict[str, Callable] = {
    "cluster_health": check_cluster_health,
    "queue_stats": check_queue_stats,
    "memory_usage": check_memory_usage,
    "consumer_analysis": check_consumer_analysis,
    "exchange_routing": check_exchange_routing,
    "permissions_audit": check_permissions_audit,
}


def run_diagnostics(config: Dict[str, Any]) -> Dict[str, Any]:
    """Execute full diagnostic suite against RabbitMQ node(s).

    Args:
        config: Configuration dictionary with rabbitmq and checks settings.

    Returns:
        Dictionary with overall status, individual check results, and target info.
    """
    results: Dict[str, Any] = {
        "status": "unknown",
        "checks": [],
        "target_host": config.get("rabbitmq", {}).get("host", "localhost"),
        "vhost": config.get("rabbitmq", {}).get("vhost", "/"),
    }

    enabled_checks = config.get("checks", list(_CHECK_FUNCTIONS.keys()))

    client = _get_mgmt_api_session(config)
    if client is None:
        results["status"] = "critical"
        results["message"] = "Failed to connect to RabbitMQ Management API"
        return results

    for check_name in enabled_checks:
        if check_name not in _CHECK_FUNCTIONS:
            logger.warning("Unknown check requested: %s", check_name)
            continue

        check_func = _CHECK_FUNCTIONS[check_name]
        try:
            check_result = check_func(client, config)
            results["checks"].append(check_result)
        except Exception as e:
            logger.error("Check %s raised exception: %s", check_name, e)
            results["checks"].append(
                {
                    "name": check_name.replace("_", " ").title(),
                    "status": "unknown",
                    "details": {"exception": str(e)},
                    "message": f"Check failed with exception: {e}",
                }
            )

    status_priority = {"critical": 0, "warning": 1, "healthy": 2, "unknown": 3}
    overall_status = "healthy"

    for check in results["checks"]:
        check_status = check.get("status", "unknown")
        if check_status in status_priority:
            if status_priority[check_status] < status_priority.get(overall_status, 4):
                overall_status = check_status

    results["status"] = overall_status

    return results

