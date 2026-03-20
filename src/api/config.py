"""Platform configuration using pydantic-settings.

Configuration is loaded from environment variables and/or a .env file.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class GatewaySettings(BaseSettings):
    """Envoy gateway settings."""
    host: str = "0.0.0.0"
    port: int = 8080
    admin_port: int = 9901
    rate_limit_rps: int = 100
    rate_limit_burst: int = 200
    request_timeout_seconds: int = 120
    max_request_body_bytes: int = 10 * 1024 * 1024  # 10 MB

    model_config = {"env_prefix": "GATEWAY_"}


class RaySettings(BaseSettings):
    """Ray cluster settings."""
    head_address: str = "auto"
    dashboard_port: int = 8265
    num_cpus: int | None = None
    num_gpus: int | None = None
    namespace: str = "llm-inference"
    runtime_env: dict | None = None

    model_config = {"env_prefix": "RAY_"}


class VLLMSettings(BaseSettings):
    """vLLM inference engine settings."""
    tensor_parallel_size: int = 1
    gpu_memory_utilization: float = Field(default=0.90, ge=0.1, le=0.99)
    max_num_seqs: int = 256
    max_num_batched_tokens: int = 32768
    max_model_len: int | None = None
    swap_space_gb: float = 4.0
    enforce_eager: bool = False
    dtype: str = "auto"
    quantization: str | None = None
    trust_remote_code: bool = False

    model_config = {"env_prefix": "VLLM_"}


class ModelConfig(BaseSettings):
    """Configuration for a single model deployment."""
    model_id: str
    model_name: str
    hf_model_path: str
    num_replicas: int = 1
    max_concurrent_queries: int = 100
    ray_actor_options: dict | None = None
    vllm_overrides: dict | None = None

    model_config = {"env_prefix": "MODEL_"}


class ObservabilitySettings(BaseSettings):
    """Prometheus / metrics settings."""
    metrics_enabled: bool = True
    metrics_port: int = 9090
    log_level: str = "INFO"
    log_format: str = "json"
    trace_enabled: bool = False

    model_config = {"env_prefix": "OBS_"}


class PlatformSettings(BaseSettings):
    """Top-level platform settings aggregating all subsystems."""
    gateway: GatewaySettings = Field(default_factory=GatewaySettings)
    ray: RaySettings = Field(default_factory=RaySettings)
    vllm: VLLMSettings = Field(default_factory=VLLMSettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)

    models_config_path: Path = Path("configs/models.yaml")
    api_keys_enabled: bool = False
    api_keys: list[str] = Field(default_factory=list)

    model_config = {"env_prefix": "PLATFORM_"}


def load_settings() -> PlatformSettings:
    """Load and return platform settings."""
    return PlatformSettings()
