"""Structured logging and metrics utilities."""

from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from typing import Any, Generator

import structlog
from prometheus_client import Counter, Gauge, Histogram, Summary


# ---------------------------------------------------------------------------
# Structured Logging
# ---------------------------------------------------------------------------

def configure_logging(level: str = "INFO", fmt: str = "json") -> None:
    """Configure structlog with the given level and format."""
    log_level = getattr(logging, level.upper(), logging.INFO)

    processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]

    if fmt == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a named structlog logger."""
    return structlog.get_logger(name)


# ---------------------------------------------------------------------------
# Prometheus Metrics
# ---------------------------------------------------------------------------

# Request metrics
REQUEST_COUNT = Counter(
    "llm_request_total",
    "Total number of inference requests",
    labelnames=["model", "status", "method"],
)

REQUEST_LATENCY = Histogram(
    "llm_request_duration_seconds",
    "Request latency in seconds",
    labelnames=["model", "method"],
    buckets=(0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0),
)

REQUEST_IN_PROGRESS = Gauge(
    "llm_requests_in_progress",
    "Number of requests currently being processed",
    labelnames=["model"],
)

# Token metrics
TOKENS_GENERATED = Counter(
    "llm_tokens_generated_total",
    "Total tokens generated",
    labelnames=["model"],
)

TOKEN_THROUGHPUT = Summary(
    "llm_token_throughput",
    "Tokens generated per second",
    labelnames=["model"],
)

TIME_TO_FIRST_TOKEN = Histogram(
    "llm_time_to_first_token_seconds",
    "Time from request to first token (streaming)",
    labelnames=["model"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0),
)

# GPU metrics
GPU_UTILIZATION = Gauge(
    "llm_gpu_utilization_percent",
    "GPU utilization percentage",
    labelnames=["node", "gpu_index"],
)

GPU_MEMORY_USED = Gauge(
    "llm_gpu_memory_used_bytes",
    "GPU memory used in bytes",
    labelnames=["node", "gpu_index"],
)

# Model metrics
MODEL_REPLICAS = Gauge(
    "llm_model_replicas",
    "Number of active replicas per model",
    labelnames=["model"],
)

MODEL_QUEUE_SIZE = Gauge(
    "llm_model_queue_size",
    "Number of requests waiting in queue per model",
    labelnames=["model"],
)

# Rate limiting metrics
RATE_LIMIT_HITS = Counter(
    "llm_rate_limit_hits_total",
    "Total rate limit rejections",
    labelnames=["client_id"],
)


@contextmanager
def track_request(model: str, method: str = "chat") -> Generator[None, None, None]:
    """Context manager to track request metrics."""
    REQUEST_IN_PROGRESS.labels(model=model).inc()
    REQUEST_COUNT.labels(model=model, status="started", method=method).inc()
    start = time.perf_counter()
    try:
        yield
        elapsed = time.perf_counter() - start
        REQUEST_LATENCY.labels(model=model, method=method).observe(elapsed)
        REQUEST_COUNT.labels(model=model, status="success", method=method).inc()
    except Exception:
        REQUEST_COUNT.labels(model=model, status="error", method=method).inc()
        raise
    finally:
        REQUEST_IN_PROGRESS.labels(model=model).dec()
