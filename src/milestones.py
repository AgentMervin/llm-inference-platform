"""Project milestone definitions embedded in code.

This module defines the project milestones, their deliverables, and status.
Import and use these to track progress programmatically, or run this module
directly to see a status report:

    python -m src.milestones
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Status(str, Enum):
    """Milestone or deliverable status."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    DONE = "done"


@dataclass
class Deliverable:
    """A single file/artifact within a milestone."""
    path: str
    description: str
    status: Status = Status.NOT_STARTED


@dataclass
class Milestone:
    """A project milestone with deliverables and acceptance criteria."""
    id: str
    title: str
    goal: str
    status: Status = Status.NOT_STARTED
    depends_on: list[str] = field(default_factory=list)
    deliverables: list[Deliverable] = field(default_factory=list)
    acceptance_criteria: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Scaffolding (already done)
# ---------------------------------------------------------------------------

SCAFFOLDING = Milestone(
    id="M0",
    title="Project Scaffolding",
    goal="Project structure, config, API models, observability, rate limiter.",
    status=Status.DONE,
    deliverables=[
        Deliverable("src/api/config.py", "Pydantic settings", Status.DONE),
        Deliverable("src/api/models.py", "OpenAI-compatible request/response models", Status.DONE),
        Deliverable("src/utils/observability.py", "Structlog + Prometheus metrics", Status.DONE),
        Deliverable("src/utils/rate_limiter.py", "Token-bucket rate limiter", Status.DONE),
        Deliverable("pyproject.toml", "Project metadata and dependencies", Status.DONE),
        Deliverable("README.md", "Architecture overview", Status.DONE),
    ],
)

# ---------------------------------------------------------------------------
# M1 — FastAPI Application Server
# ---------------------------------------------------------------------------

M1 = Milestone(
    id="M1",
    title="FastAPI Application Server",
    goal=(
        "Working HTTP API server that accepts OpenAI-compatible requests "
        "and returns mock responses. Runnable locally with no GPU."
    ),
    depends_on=["M0"],
    deliverables=[
        Deliverable("src/api/app.py", "FastAPI application with lifespan, CORS, error handling"),
        Deliverable("src/api/routes.py", "POST /v1/chat/completions, GET /v1/models, GET /health"),
        Deliverable("src/api/dependencies.py", "Dependency injection (settings, rate limiter, registry)"),
        Deliverable("src/api/middleware.py", "Request ID middleware, auth, request logging"),
        Deliverable("tests/unit/test_api.py", "Unit tests for API routes"),
    ],
    acceptance_criteria=[
        "uvicorn src.api.app:app starts on port 8000",
        "POST /v1/chat/completions returns valid mock OpenAI response",
        "POST /v1/chat/completions with stream=true returns SSE chunks",
        "GET /v1/models returns model list",
        "GET /health returns health status",
        "Rate limiter rejects excess requests with 429",
        "Request ID in every response header",
        "All unit tests pass",
    ],
)

# ---------------------------------------------------------------------------
# M2 — vLLM Inference Engine
# ---------------------------------------------------------------------------

M2 = Milestone(
    id="M2",
    title="vLLM Inference Engine Integration",
    goal="Wrap vLLM as a swappable inference backend with mock fallback.",
    depends_on=["M1"],
    deliverables=[
        Deliverable("src/inference/base.py", "BaseEngine protocol class"),
        Deliverable("src/inference/engine.py", "VLLMEngine wrapping AsyncLLMEngine"),
        Deliverable("src/inference/mock_engine.py", "MockEngine for local dev/testing"),
        Deliverable("src/api/model_registry.py", "Load models.yaml, track available models"),
        Deliverable("configs/models.yaml", "Model registry config"),
        Deliverable("tests/unit/test_engine.py", "Engine tests using MockEngine"),
    ],
    acceptance_criteria=[
        "BaseEngine protocol defines generate() and generate_stream()",
        "MockEngine returns fake tokens with realistic delays",
        "VLLMEngine wraps vllm.AsyncLLMEngine with error handling",
        "models.yaml defines at least 2 model entries",
        "FastAPI routes call engine via dependency injection",
        "Streaming works end-to-end: engine → SSE → client",
        "Prometheus metrics recorded per request",
    ],
)

# ---------------------------------------------------------------------------
# M3 — Ray Serve Model Serving
# ---------------------------------------------------------------------------

M3 = Milestone(
    id="M3",
    title="Ray Serve Model Serving Layer",
    goal="Deploy models via Ray Serve for distributed serving and scaling.",
    depends_on=["M2"],
    deliverables=[
        Deliverable("src/serving/deployment.py", "Ray Serve deployment wrapping VLLMEngine"),
        Deliverable("src/serving/router.py", "Model router: model name → Ray Serve handle"),
        Deliverable("src/serving/app.py", "Entrypoint: init Ray, deploy models, start serving"),
        Deliverable("src/serving/autoscaler.py", "Autoscaling policy (queue depth / GPU util)"),
        Deliverable("tests/unit/test_serving.py", "Tests with mock Ray Serve deployments"),
    ],
    acceptance_criteria=[
        "python -m src.serving.app deploys model replicas on Ray",
        "Router dispatches requests to correct model deployment",
        "Multiple replicas handle concurrent requests",
        "Autoscaler adjusts replicas based on load",
        "Graceful shutdown drains in-flight requests",
        "Works with MockEngine (no GPU) and VLLMEngine (GPU)",
    ],
)

# ---------------------------------------------------------------------------
# M4 — Envoy AI Gateway
# ---------------------------------------------------------------------------

M4 = Milestone(
    id="M4",
    title="Envoy AI Gateway Configuration",
    goal="Configure Envoy as HTTP gateway with model-based routing.",
    depends_on=["M1"],
    deliverables=[
        Deliverable("configs/envoy.yaml", "Envoy config (listeners, clusters, routes)"),
        Deliverable("src/gateway/envoy_config.py", "Python utility to generate Envoy YAML"),
        Deliverable("configs/rate_limit.yaml", "Envoy rate limit config"),
        Deliverable("docker/gateway/Dockerfile", "Envoy gateway Docker image"),
        Deliverable("tests/integration/test_gateway.py", "Integration tests: Envoy → backend"),
    ],
    acceptance_criteria=[
        "Envoy listens on :8080, proxies to backend on :8000",
        "Model-based routing: model=llama3 → ray-llama3-service",
        "Rate limiting at gateway level",
        "Request timeout 120s, max body 10MB",
        "Health check on admin port :9901",
        "Access logs with request ID, model, latency",
    ],
)

# ---------------------------------------------------------------------------
# M5 — Docker Compose
# ---------------------------------------------------------------------------

M5 = Milestone(
    id="M5",
    title="Dockerization & Local Compose Stack",
    goal="Containerize all components, run full stack locally.",
    depends_on=["M1", "M4"],
    deliverables=[
        Deliverable("docker/gateway/Dockerfile", "Envoy gateway image"),
        Deliverable("docker/serving/Dockerfile", "Ray Serve + FastAPI image"),
        Deliverable("docker/worker/Dockerfile", "vLLM worker image"),
        Deliverable("docker-compose.yaml", "Full local stack"),
        Deliverable("docker-compose.gpu.yaml", "GPU override"),
        Deliverable("scripts/build.sh", "Build all Docker images"),
    ],
    acceptance_criteria=[
        "docker compose up starts Envoy → API → mock workers",
        "End-to-end: curl localhost:8080/v1/chat/completions works",
        "Health checks in compose",
        "Structured JSON logs",
        "GPU override passes NVIDIA runtime",
    ],
)

# ---------------------------------------------------------------------------
# M6 — Kubernetes
# ---------------------------------------------------------------------------

M6 = Milestone(
    id="M6",
    title="Kubernetes Deployment",
    goal="Full K8s manifests for production with GPU scheduling.",
    depends_on=["M3", "M4", "M5"],
    deliverables=[
        Deliverable("k8s/base/namespace.yaml", "llm-inference namespace"),
        Deliverable("k8s/envoy/deployment.yaml", "Envoy gateway deployment"),
        Deliverable("k8s/envoy/configmap.yaml", "Envoy config as ConfigMap"),
        Deliverable("k8s/ray/cluster.yaml", "Ray cluster via KubeRay"),
        Deliverable("k8s/vllm/deployment.yaml", "vLLM worker pods with GPU requests"),
        Deliverable("k8s/base/hpa.yaml", "Horizontal Pod Autoscaler"),
        Deliverable("k8s/kustomization.yaml", "Kustomize overlay"),
        Deliverable("scripts/deploy.sh", "Deployment script"),
    ],
    acceptance_criteria=[
        "kubectl apply -k k8s/ deploys full stack",
        "Envoy exposed via LoadBalancer/Ingress",
        "vLLM workers scheduled on GPU nodes",
        "HPA scales workers",
        "Readiness/liveness probes on all pods",
    ],
)

# ---------------------------------------------------------------------------
# M7 — Observability
# ---------------------------------------------------------------------------

M7 = Milestone(
    id="M7",
    title="Observability Stack",
    goal="Prometheus + Grafana dashboards for full visibility.",
    depends_on=["M5"],
    deliverables=[
        Deliverable("k8s/monitoring/prometheus.yaml", "Prometheus deployment"),
        Deliverable("k8s/monitoring/grafana.yaml", "Grafana deployment"),
        Deliverable("configs/grafana/llm-dashboard.json", "Grafana dashboard JSON"),
        Deliverable("docker-compose.monitoring.yaml", "Monitoring for local stack"),
    ],
    acceptance_criteria=[
        "Prometheus scrapes API + vLLM metrics",
        "Grafana dashboard: latency, throughput, GPU util, replicas",
        "Alerts for high latency and GPU OOM",
        "Works in Docker Compose and Kubernetes",
    ],
)

# ---------------------------------------------------------------------------
# M8 — Testing
# ---------------------------------------------------------------------------

M8 = Milestone(
    id="M8",
    title="Testing & Load Testing",
    goal="Comprehensive test suite + Locust load testing.",
    depends_on=["M1"],
    deliverables=[
        Deliverable("tests/unit/", "Unit tests for all modules"),
        Deliverable("tests/integration/", "Integration tests"),
        Deliverable("tests/load/locustfile.py", "Locust load test"),
        Deliverable("tests/load/scenarios.py", "Load test scenarios"),
        Deliverable(".github/workflows/ci.yaml", "CI pipeline"),
    ],
    acceptance_criteria=[
        "Unit test coverage > 80%",
        "Integration tests run with MockEngine",
        "Locust simulates 100+ concurrent users",
        "CI runs ruff, mypy, pytest on every push",
    ],
)

# ---------------------------------------------------------------------------
# All milestones
# ---------------------------------------------------------------------------

ALL_MILESTONES: list[Milestone] = [SCAFFOLDING, M1, M2, M3, M4, M5, M6, M7, M8]


def print_status() -> None:
    """Print a status report of all milestones."""
    status_icons = {
        Status.DONE: "✅",
        Status.IN_PROGRESS: "🔧",
        Status.NOT_STARTED: "⬜",
    }

    print("=" * 60)
    print("LLM Inference Platform — Milestone Status")
    print("=" * 60)

    for ms in ALL_MILESTONES:
        icon = status_icons[ms.status]
        deps = f" (depends: {', '.join(ms.depends_on)})" if ms.depends_on else ""
        print(f"\n{icon} {ms.id}: {ms.title}{deps}")
        print(f"   {ms.goal}")

        for d in ms.deliverables:
            d_icon = status_icons[d.status]
            print(f"   {d_icon} {d.path} — {d.description}")

    print("\n" + "=" * 60)
    done = sum(1 for ms in ALL_MILESTONES if ms.status == Status.DONE)
    total = len(ALL_MILESTONES)
    print(f"Progress: {done}/{total} milestones complete")
    print("=" * 60)


if __name__ == "__main__":
    print_status()
