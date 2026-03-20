# Distributed LLM Inference Platform

A scalable LLM inference platform using **Envoy AI Gateway**, **Ray Serve**, **vLLM**, and **Kubernetes** for high-throughput, GPU-accelerated model serving with an OpenAI-compatible API.

## Architecture

```
Client
   ↓
Envoy AI Gateway (routing, rate limiting, auth)
   ↓
Ray Serve (model router, replica management)
   ↓
vLLM Workers (PagedAttention, continuous batching)
   ↓
GPU Nodes (CUDA-optimized inference)
```

## Components

| Component     | Responsibility                          |
|---------------|----------------------------------------|
| Envoy Gateway | API routing, rate limiting, auth hooks |
| Ray Serve     | Distributed model serving & scaling    |
| vLLM          | High-performance LLM inference         |
| Kubernetes    | Orchestration, GPU scheduling, scaling |

## Project Structure

```
llm-inference-platform/
├── src/
│   ├── gateway/           # Envoy gateway configuration
│   ├── serving/           # Ray Serve model serving layer
│   ├── inference/         # vLLM inference engine wrapper
│   ├── api/               # OpenAI-compatible API models
│   └── utils/             # Shared utilities
├── k8s/
│   ├── base/              # Base Kubernetes manifests
│   ├── envoy/             # Envoy gateway deployment
│   ├── ray/               # Ray cluster deployment
│   ├── vllm/              # vLLM worker deployment
│   ├── monitoring/        # Prometheus + Grafana
│   └── kustomization.yaml
├── docker/
│   ├── gateway/           # Envoy gateway Dockerfile
│   ├── serving/           # Ray Serve Dockerfile
│   └── worker/            # vLLM worker Dockerfile
├── configs/
│   ├── models.yaml        # Model registry configuration
│   ├── envoy.yaml         # Envoy gateway config
│   └── ray.yaml           # Ray cluster config
├── tests/
│   ├── unit/
│   ├── integration/
│   └── load/
├── scripts/               # Deployment & utility scripts
├── pyproject.toml
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Kubernetes cluster with GPU nodes
- NVIDIA Container Toolkit

### Local Development

```bash
# Install dependencies
pip install -e ".[dev]"

# Run the API server locally (without GPU)
python -m src.serving.app --model mock --port 8000

# Run tests
pytest tests/
```

### Kubernetes Deployment

```bash
# Build and push images
./scripts/build.sh

# Deploy to cluster
kubectl apply -k k8s/

# Verify deployment
kubectl get pods -n llm-inference
```

## API Usage

### Chat Completions (OpenAI-compatible)

```bash
curl -X POST http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $API_KEY" \
  -d '{
    "model": "llama3",
    "messages": [
      {"role": "user", "content": "Hello, how are you?"}
    ],
    "max_tokens": 256,
    "stream": true
  }'
```

### List Models

```bash
curl http://localhost:8080/v1/models \
  -H "Authorization: Bearer $API_KEY"
```

## Model Routing

Envoy routes requests to the correct Ray Serve deployment based on the `model` field:

| Model       | Backend Service        |
|-------------|----------------------|
| `llama3`    | ray-llama3-service   |
| `mistral`   | ray-mistral-service  |

## Monitoring

- **Prometheus**: `http://localhost:9090` — metrics collection
- **Grafana**: `http://localhost:3000` — dashboards

Key metrics:
- Request latency (p50, p95, p99)
- Token throughput (tokens/sec)
- GPU utilization per node
- Active model replicas
- Rate limiting stats

## License

MIT
