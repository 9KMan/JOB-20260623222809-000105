markdown
// OUT_OF_SCOPE.md
markdown
// OUT_OF_SCOPE.md
# Out of Scope

The following items are explicitly NOT included in this build of the
**Senior RabbitMQ SME & Architect** engagement profile.

## Out of Scope

The following items from `SPEC.md` (and adjacent RabbitMQ consulting
concerns) are intentionally excluded from this build:

- **Live client cluster access** — No production RabbitMQ nodes, credentials,
  or client-owned endpoints are wired into this build. All diagnostic scripts
  run against user-supplied endpoints at engagement time.
- **Active remediation / change execution** — Findings are reported; this
  build does not perform in-place configuration changes, version upgrades, or
  rolling restarts against a client cluster.
- **24/7 on-call or incident response** — Engagement is scoped to scheduled
  health checks, assessments, and audits; sustained incident response,
  pager rotation, and SLA-bound support are excluded.
- **Custom plugin or Erlang/OTP development** — Plugin authoring, custom
  exchanges, and RabbitMQ forks are not part of this engagement.
- **Migration execution** — Architecture and migration *recommendations* are
  in scope; executing cutovers, dual-writes, or data backfills is not.
- **Federation / shovel implementation** — Topology and design guidance only;
  building and operating cross-cluster links is excluded.
- **Non-RabbitMQ brokers** — Kafka, ActiveMQ, NATS, Redis Streams, and other
  message brokers are not assessed or supported.
- **Application-level code review** — Producer/consumer code in client
  applications is referenced for context only; full code audits of
  application services are out of scope.
- **Network and OS hardening beyond broker** — Firewall, kernel tuning, and
  host-level security are reported as findings but not implemented.
- **Capacity provisioning** — Sizing estimates may be provided; procuring,
  provisioning, or paying for cloud or on-prem infrastructure is excluded.
- **Client-side training programs** — Ad-hoc knowledge transfer during
  engagement is in scope; structured training curricula and certification
  prep are not.
- **Legal, compliance, and contractual deliverables** — Regulatory filings,
  formal compliance attestations (SOC 2, PCI, HIPAA), and contract drafting
  are excluded. Findings may *inform* such work; this build does not
  produce them.

## Future Phases

The following items could reasonably be addressed in a follow-up build or
a separate engagement track:

- **Automated monitoring agent** — A long-running service that continuously
  scrapes RabbitMQ Prometheus exporters and pages on threshold breach.
- **Self-service health check portal** — A web UI where clients run the
  health check scripts against their own clusters and download reports.
- **Drift detection and config baselines** — GitOps-style tracking of
  `rabbitmq.conf`, definitions, and policies against a golden baseline.
- **Capacity planning models** — Quantitative models for predicting
  memory, disk, and connection limits from observed traffic patterns.
- **Runbook automation** — Executable runbooks (e.g. Ansible, Terraform)
  for the remediation steps currently delivered as Markdown only.
- **Cross-broker consulting track** — Expand the SME role to cover Kafka
  and other brokers for clients running heterogeneous messaging estates.
- **Training and certification offering** — Structured curriculum for
  client operators covering RabbitMQ internals, Erlang VM, and HA
  patterns.
- **Continuous compliance dashboard** — Continuous validation of
  CIS/STIG-style controls for RabbitMQ, surfaced in Grafana.
- **Disaster recovery rehearsal service** — Scheduled failover and
  restore exercises with measurable RTO/RPO reporting.

## Notes

- The deliverable set for this build is the engagement profile and its
  supporting artifacts (health check scripts, assessment report, security
  audit, performance analysis, executive summary). Anything requiring
  client-specific access, hands-on-keyboard execution, or recurring
  operational ownership is out of scope by design.
- Items listed under *Future Phases* are not commitments; they are
  candidate directions for subsequent milestones once the core
  consulting engagement is validated.


