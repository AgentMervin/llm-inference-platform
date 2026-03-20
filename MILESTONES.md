# Project Milestones — Distributed LLM Inference Platform

> **Tech stack**: Python + YAML only. No Go, no C++, no gRPC.
> - HTTP/REST everywhere (OpenAI-compatible)
> - Envoy = pre-built image + YAML config
> - All application code = Python (FastAPI, Ray Serve, vLLM)
> - Infrastructure = Kubernetes YAML manifests

---

## What's Already Done (Scaffolding)

| File | Status | Description |
|------|--------|-------------|
| `src/api/config.py` | ✅ Done | Pydantic settings (Gateway, Ray, vLLM, Observability) |
| `src/api/models.py` | ✅ Done | OpenAI-compatible request/response Pydantic models |
| `src/utils/observability.py` | ✅ Done | Structlog + Prometheus metrics (counters, histograms, gauges) |
| `src/utils/rate_limiter.py` | ✅ Done | Token-bucket per-client rate limiter |
| `pyproject.toml` | ✅ Done | Dependencies, dev tools, project metadata |
| `README.md` | ✅ Done | Architecture overview, usage examples |

---

## Milestone 1 — FastAPI Application Server

**Goal**: A working HTTP API server that accepts OpenAI-compatible requests and returns mock responses. Runnable locally with no GPU, no Ray, no vLLM.

### Deliverables

| File | Description |
|------|-------------|
| `src/api/app.py` | FastAPI application with lifespan, CORS, error handling |
| `src/api/routes.py` | Route handlers: `POST /v1/chat/completions`, `GET /v1/models`, `GET /health` |
| `src/api/dependencies.py` | FastAPI dependency injection (settings, rate limiter, model registry) |
| `src/api/middleware.py` | Request ID middleware, auth middleware, request logging |
| `tests/unit/test_api.py` | Unit tests for routes using httpx + pytest |

### Acceptance Criteria

- [ ] `uvicorn src.api.app:app` starts and serves on port 8000
- [ ] `POST /v1/chat/completions` returns a valid mock response matching OpenAI schema
- [ ] `POST /v1/chat/completions` with `"stream": true` returns SSE chunks
- [ ] `GET /v1/models` returns a model list
- [ ] `GET /health` returns health status
- [ ] Rate limiter rejects excess requests with 429
- [ ] Request ID attached to every response header
- [ ] All unit tests pass

### Key Design Decisions

- Mock inference backend (returns canned responses) — real engine comes in M2
- Streaming via `StreamingResponse` + Server-Sent Events (SSE)
- Dependency injection pattern so backends are swappable

---

## Milestone 2 — vLLM Inference Engine Integration

**Goal**: Wrap vLLM as a Python inference backend. The FastAPI server calls into it for real model inference.

### Deliverables

| File | Description |
|------|-------------|
| `src/inference/engine.py` | `VLLMEngine` class — wraps `vllm.AsyncLLMEngine` |
| `src/inference/mock_engine.py` | `MockEngine` for local dev/testing (no GPU needed) |
| `src/inference/base.py` | `BaseEngine` abstract interface (protocol class) |
| `configs/models.yaml` | Model registry config (model name → HF path, params) |
| `src/api/model_registry.py` | Load `models.yaml`, track available models |
| `tests/unit/test_engine.py` | Tests using MockEngine |

### Acceptance Criteria

- [ ] `BaseEngine` protocol defines `generate()` and `generate_stream()` async methods
- [ ] `MockEngine` implements the protocol, returns fake tokens with realistic delays
- [ ] `VLLMEngine` wraps `vllm.AsyncLLMEngine` with proper error handling
- [ ] `models.yaml` defines at least 2 model entries (e.g., llama3, mistral)
- [ ] FastAPI routes call engine through dependency injection (engine is swappable)
- [ ] Streaming works end-to-end: engine yields tokens → SSE chunks to client
- [ ] Prometheus metrics recorded per request (latency, token count, TTFT)

### Key Design Decisions

- Protocol-based interface (`BaseEngine`) so mock and real engines are interchangeable
- `AsyncLLMEngine` for non-blocking inference in the async FastAPI event loop
- `models.yaml` as a simple model registry (not a database)

---

## Milestone 3 — Ray Serve Model Serving Layer

**Goal**: Deploy models via Ray Serve for distributed serving, replica management, and horizontal scaling.

### Deliverables

| File | Description |
|------|-------------|
| `src/serving/deployment.py` | Ray Serve `@serve.deployment` wrapping `VLLMEngine` |
| `src/serving/router.py` | Model router — maps model name → Ray Serve handle |
| `src/serving/app.py` | Entrypoint: initializes Ray, deploys models, starts serving |
| `src/serving/autoscaler.py` | Custom autoscaling policy based on queue depth / GPU util |
| `tests/unit/test_serving.py` | Tests with mock Ray Serve deployments |

### Acceptance Criteria

- [ ] `python -m src.serving.app` connects to Ray and deploys model replicas
- [ ] Router correctly dispatches requests to the right model deployment
- [ ] Multiple replicas of same model handle concurrent requests
- [ ] Autoscaler increases/decreases replicas based on load
- [ ] Graceful shutdown: drain in-flight requests before stopping replicas
- [ ] Health checks report per-model replica status
- [ ] Works with `MockEngine` locally (no GPU) and `VLLMEngine` on GPU nodes

### Key Design Decisions

- Each model is a separate Ray Serve deployment (independent scaling)
- Router is a lightweight FastAPI/Ray Serve ingress that forwards requests
- Autoscaler checks queue depth + request latency to decide scaling

---

## Milestone 4 — Envoy AI Gateway Configuration

**Goal**: Configure Envoy as the API gateway in front of the Ray Serve layer. Envoy handles routing, rate limiting, auth, and observability — all via YAML config.

### Deliverables

| File | Description |
|------|-------------|
| `configs/envoy.yaml` | Main Envoy config (listeners, clusters, routes) |
| `src/gateway/envoy_config.py` | Python utility to generate/template Envoy YAML from settings |
| `configs/rate_limit.yaml` | Envoy rate limit service config |
| `docker/gateway/Dockerfile` | Envoy gateway Docker image |
| `tests/integration/test_gateway.py` | Integration tests hitting Envoy → backend |

### Acceptance Criteria

- [ ] Envoy listens on port 8080, proxies to backend on port 8000
- [ ] Route `/v1/chat/completions` with `model=llama3` → `ray-llama3-service` cluster
- [ ] Route `/v1/chat/completions` with `model=mistral` → `ray-mistral-service` cluster
- [ ] `GET /v1/models` proxied to backend
- [ ] Rate limiting: per-client request limits enforced at gateway level
- [ ] Request timeout: 120s max for inference requests
- [ ] Max request body: 10MB
- [ ] Health check endpoint on Envoy admin port (:9901)
- [ ] Access logs with request ID, model, latency

### Key Design Decisions

- Envoy does model-based routing via Lua filter or header-based route matching
  - Parse `model` from JSON body → set header → route by header
- Rate limiting at gateway level (complements application-level rate limiter)
- No custom Envoy filters (C++) — use built-in filters + Lua only

---

## Milestone 5 — Dockerization & Local Compose Stack

**Goal**: Containerize all components. Run the full stack locally with Docker Compose (without GPU / Kubernetes).

### Deliverables

| File | Description |
|------|-------------|
| `docker/gateway/Dockerfile` | Envoy gateway image |
| `docker/serving/Dockerfile` | Ray Serve + FastAPI image |
| `docker/worker/Dockerfile` | vLLM worker image |
| `docker-compose.yaml` | Full local stack (Envoy, API, mock workers) |
| `docker-compose.gpu.yaml` | Override for GPU-enabled workers |
| `scripts/build.sh` | Build all Docker images |

### Acceptance Criteria

- [ ] `docker compose up` starts: Envoy → API server → mock workers
- [ ] End-to-end request works: `curl localhost:8080/v1/chat/completions`
- [ ] Each service has health checks in compose
- [ ] Logs are structured JSON and visible via `docker compose logs`
- [ ] GPU override compose file passes through NVIDIA runtime
- [ ] Images are reasonably sized (multi-stage builds)

### Key Design Decisions

- MockEngine by default in compose (no GPU required for dev)
- GPU compose override for testing with real models
- Shared network so Envoy can reach backend services by hostname

---

## Milestone 6 — Kubernetes Deployment

**Goal**: Full Kubernetes manifests for production deployment with GPU scheduling.

### Deliverables

| File | Description |
|------|-------------|
| `k8s/base/namespace.yaml` | `llm-inference` namespace |
| `k8s/envoy/deployment.yaml` | Envoy gateway deployment + service |
| `k8s/envoy/configmap.yaml` | Envoy config as ConfigMap |
| `k8s/ray/cluster.yaml` | Ray cluster (head + workers) via KubeRay |
| `k8s/ray/service.yaml` | Ray head service |
| `k8s/vllm/deployment.yaml` | vLLM worker pods with GPU resource requests |
| `k8s/vllm/service.yaml` | vLLM worker service |
| `k8s/base/hpa.yaml` | Horizontal Pod Autoscaler for workers |
| `k8s/kustomization.yaml` | Kustomize overlay |
| `scripts/deploy.sh` | Deployment script |

### Acceptance Criteria

- [ ] `kubectl apply -k k8s/` deploys the entire stack
- [ ] Envoy gateway exposed via LoadBalancer/Ingress
- [ ] Ray head and worker pods running
- [ ] vLLM workers scheduled on GPU nodes (`nvidia.com/gpu` resource)
- [ ] HPA scales workers based on CPU/custom metrics
- [ ] ConfigMaps for Envoy config and model registry
- [ ] Secrets for API keys
- [ ] Readiness/liveness probes on all pods
- [ ] Resource limits set on all containers

### Key Design Decisions

- KubeRay operator for Ray cluster lifecycle
- GPU nodes labeled and tainted, workers have tolerations
- Kustomize for environment overlays (dev/staging/prod)

---

## Milestone 7 — Observability Stack

**Goal**: Prometheus metrics collection + Grafana dashboards for full visibility.

### Deliverables

| File | Description |
|------|-------------|
| `k8s/monitoring/prometheus.yaml` | Prometheus deployment + ServiceMonitor |
| `k8s/monitoring/grafana.yaml` | Grafana deployment |
| `k8s/monitoring/dashboards/` | Pre-built Grafana dashboard JSON |
| `configs/grafana/llm-dashboard.json` | Dashboard: latency, throughput, GPU util |
| `docker-compose.monitoring.yaml` | Add Prometheus + Grafana to local stack |

### Acceptance Criteria

- [ ] Prometheus scrapes metrics from API server and vLLM workers
- [ ] Grafana dashboard shows:
  - Request latency (p50/p95/p99)
  - Token throughput (tokens/sec)
  - GPU utilization per node
  - Active model replicas
  - Rate limit hits
  - Queue depth per model
- [ ] Alerts for high latency (>5s p99) and GPU OOM
- [ ] Works in both Docker Compose and Kubernetes

### Key Design Decisions

- Reuse Prometheus metrics already defined in `src/utils/observability.py`
- Pre-built dashboard JSON, not manual Grafana setup
- ServiceMonitor CRD for Kubernetes, static config for Docker Compose

---

## Milestone 8 — Testing & Load Testing

**Goal**: Comprehensive test suite + load testing with Locust.

### Deliverables

| File | Description |
|------|-------------|
| `tests/unit/` | Unit tests for all modules |
| `tests/integration/` | Integration tests (API → engine → response) |
| `tests/load/locustfile.py` | Locust load test simulating concurrent users |
| `tests/load/scenarios.py` | Test scenarios (burst, sustained, mixed models) |
| `.github/workflows/ci.yaml` | CI pipeline (lint, type check, test) |

### Acceptance Criteria

- [ ] Unit test coverage > 80%
- [ ] Integration tests run with MockEngine (no GPU in CI)
- [ ] Locust load test can simulate 100+ concurrent users
- [ ] CI runs on every push: ruff, mypy, pytest
- [ ] Load test reports: RPS, latency percentiles, error rate

---

## Summary Timeline

| Milestone | Description | Dependencies |
|-----------|-------------|--------------|
| **M1** | FastAPI API Server | Scaffolding (done) |
| **M2** | vLLM Inference Engine | M1 |
| **M3** | Ray Serve Model Serving | M2 |
| **M4** | Envoy AI Gateway Config | M1 |
| **M5** | Docker Compose Stack | M1 + M4 |
| **M6** | Kubernetes Deployment | M3 + M4 + M5 |
| **M7** | Observability Stack | M5 or M6 |
| **M8** | Testing & Load Testing | M1+ (incremental) |

```
Dependency Graph:

Scaffolding (done)
    │
    ├── M1 (FastAPI)
    │     ├── M2 (vLLM Engine)
    │     │     └── M3 (Ray Serve)
    │     │           └── M6 (Kubernetes)
    │     ├── M4 (Envoy Gateway)
    │     │     └── M5 (Docker Compose)
    │     │           └── M6 (Kubernetes)
    │     └── M8 (Tests — incremental across all)
    │
    └── M7 (Observability — after M5 or M6)
```

---

## How to Start

**Start with M1.** When ready, say:

> "Let's implement Milestone 1"

Each milestone will be implemented incrementally, file by file, with tests.
