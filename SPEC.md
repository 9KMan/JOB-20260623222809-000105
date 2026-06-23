# Specification: I am looking for a RabbitMQ SME to work as a RabbitMQ consultant to perform health checks and assessments on RabbitMQ installations for clients. This will include analyzing the RabbitMQ configuration, architecture, and code interfacing with Rabbit. Requires a high level of expertise and understanding of RabbitMQ. These will be ongoing Engagements, which will be for Two to Four weeks at a time, but could be longer. This individual will also be responsible for customer support requests.

## 1. Project Overview

**Project:** I am looking for a RabbitMQ SME to work as a RabbitMQ consultant to perform health checks and assessments on RabbitMQ installations for clients. This will include analyzing the RabbitMQ configuration, architecture, and code interfacing with Rabbit. Requires a high level of expertise and understanding of RabbitMQ. These will be ongoing Engagements, which will be for Two to Four weeks at a time, but could be longer. This individual will also be responsible for customer support requests.
**GitHub Repo:** https://github.com/9KMan/JOB-20260623222809-000105
**Lead:** 
**Client:** Unknown (consulting firm)
**Tier:** MICRO
**Budget:** $50-$100/hr
**Rate:** N/A
**Timeline:** 4-8 weeks

## 2. Technical Stack

Solution Architecture · Docker · Software Architecture & Design · RabbitMQ · Apache ActiveMQ · Messaging System · Queueing · Erlang · Infrastructure Management · Microservice

## 3. Architecture

- DevOps: Docker + docker-compose for containerization

### API Design
- RESTful endpoints with JSON request/response
- Authentication via JWT (HS256) or bcrypt
- Middleware for logging, error handling, CORS
- Versioned routes (/api/v1/...) where applicable

### Data Layer
- PostgreSQL as primary datastore
- Connection pooling via PGBouncer or similar
- Migration management via Alembic or raw SQL
- Indexes on foreign keys and high-cardinality columns

### Frontend (if applicable)
- Single-page application or server-rendered pages
- Responsive UI with modern CSS/JS framework
- State management for complex client-side logic

## 4. Data Model

### Core Entities
- Define entity schema based on job requirements
- Use UUIDs for primary keys (not auto-increment)
- Add created_at / updated_at timestamps to all tables
- Soft-delete pattern where appropriate

### Relationships
- Foreign key constraints with ON DELETE CASCADE
- Many-to-many via junction tables
- Eager loading for nested relationships in API

## 5. Project Structure

```
├── api/                  # FastAPI / Express routes + schemas
├── models/               # DB models / SQLAlchemy / Prisma
├── services/             # Business logic layer
├── workers/              # Background jobs (Celery, BullMQ, etc.)
├── migrations/           # DB migrations (Alembic / Flyway)
├── tests/                # Unit + integration tests
├── Dockerfile            # Production container
├── docker-compose.yml    # Local dev environment
└── README.md             # Setup instructions
```

## 6. Out of Scope

- Mobile apps (web only unless explicitly specified)
- Multi-tenant / white-label customization
- Performance optimization at 1M+ user scale

## 7. Acceptance Criteria

- [ ] Frontend UI implemented, responsive, and functional
- [ ] Docker image builds and runs successfully

**GitHub Repo:** https://github.com/9KMan/JOB-20260623222809-000105
