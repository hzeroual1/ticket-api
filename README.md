# ticket-api

[![CI](https://github.com/hzeroual1/ticket-api/actions/workflows/ci.yml/badge.svg)](https://github.com/hzeroual1/ticket-api/actions/workflows/ci.yml)

A small event ticketing REST API (FastAPI). It is the **system under test** for a series of
QA and AWS DevOps portfolio projects: the same API gets an API test framework, a serverless
AWS deployment with Terraform, a Kubernetes setup with quality gates, load tests and an LLM
support agent.

| Project | Repo |
| --- | --- |
| 1. API test automation | [`ticket-api-tests`](https://github.com/hzeroual1/ticket-api-tests) |
| 2. Serverless on AWS with Terraform and CI/CD | `ticket-api-aws` (planned) |
| 3. Containers and Kubernetes with quality gates | `ticket-api-k8s` (planned) |
| 4. Load tests and observability | `ticket-api-performance` (planned) |
| 5. LLM and agent evaluation | `llm-agent-eval` (planned) |

## What it does

| Method | Path | Description | Errors |
| --- | --- | --- | --- |
| GET | `/health` | Liveness check, no API key needed | – |
| POST | `/events` | Create an event | 401, 422 |
| GET | `/events` | List events, soonest first | 401 |
| GET | `/events/{id}` | Get one event with live availability | 401, 404, 422 |
| POST | `/events/{id}/bookings` | Book 1–10 tickets | 401, 404, 409 sold out or started, 422 |
| GET | `/bookings/{id}` | Get a booking | 401, 404, 422 |
| POST | `/bookings/{id}/cancel` | Cancel a booking and release its seats | 401, 404, 409 already cancelled |

All endpoints except `/health` need an `X-API-Key` header. Interactive docs are at `/docs`.

Business rules:

- An event cannot be overbooked, not even by parallel requests.
- Bookings are rejected once the event has started.
- Cancelling releases the seats; cancelling twice is a conflict.
- Input is validated strictly: unknown fields, wrong types and naive timestamps are rejected.

## Architecture

```mermaid
flowchart LR
    C[Client] -->|HTTP + X-API-Key| R[FastAPI routes]
    R --> A[Auth]
    R --> S[TicketService<br/>business rules]
    S --> P[(Repository protocol)]
    P --> M[InMemoryRepository<br/>today]
    P -.-> D[DynamoDB repository<br/>project 2]
```

The service only knows the `Repository` protocol, so project 2 can swap in DynamoDB without
touching the business rules.

## Run it in under 5 minutes

Needs Python 3.12 or newer.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn ticket_api.main:app --reload
```

Open <http://127.0.0.1:8000/docs>. The local API key is `local-dev-key`; set
`TICKET_API_KEYS` (comma-separated) to use your own.

## Tests in this repo

```bash
pytest --cov
```

This repo holds the **unit tests** (business rules with a fake clock, model validation) and a
few HTTP-layer checks. The full black-box API suite lives in
[`ticket-api-tests`](https://github.com/hzeroual1/ticket-api-tests); CI here runs it against a
real server on every pull request.

## License

MIT
