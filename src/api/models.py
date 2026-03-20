"""OpenAI-compatible API request and response models.

These Pydantic models define the contract for the inference API,
ensuring full compatibility with the OpenAI Chat Completions API.
"""

from __future__ import annotations

import time
import uuid
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared / Common
# ---------------------------------------------------------------------------

class Role(str, Enum):
    """Chat message roles."""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class ChatMessage(BaseModel):
    """A single message in a chat conversation."""
    role: Role
    content: str | None = None
    name: str | None = None


class UsageInfo(BaseModel):
    """Token usage statistics for a completion."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


# ---------------------------------------------------------------------------
# Chat Completion Request
# ---------------------------------------------------------------------------

class ChatCompletionRequest(BaseModel):
    """OpenAI-compatible chat completion request."""
    model: str = Field(..., description="Model identifier (e.g. 'llama3', 'mistral')")
    messages: list[ChatMessage] = Field(..., min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    top_p: float = Field(default=1.0, ge=0.0, le=1.0)
    max_tokens: int | None = Field(default=None, ge=1, le=32768)
    stream: bool = False
    stop: str | list[str] | None = None
    presence_penalty: float = Field(default=0.0, ge=-2.0, le=2.0)
    frequency_penalty: float = Field(default=0.0, ge=-2.0, le=2.0)
    n: int = Field(default=1, ge=1, le=16)
    user: str | None = None

    # Platform-specific extensions
    request_id: str | None = Field(default=None, description="Client-specified request ID")
    priority: int = Field(default=0, ge=0, le=10, description="Request priority (0=normal)")


# ---------------------------------------------------------------------------
# Chat Completion Response
# ---------------------------------------------------------------------------

class ChoiceDelta(BaseModel):
    """Streamed token delta."""
    role: Role | None = None
    content: str | None = None


class ChatCompletionChoice(BaseModel):
    """A single completion choice."""
    index: int = 0
    message: ChatMessage
    finish_reason: str | None = "stop"


class ChatCompletionStreamChoice(BaseModel):
    """A single streamed completion choice."""
    index: int = 0
    delta: ChoiceDelta
    finish_reason: str | None = None


class ChatCompletionResponse(BaseModel):
    """OpenAI-compatible chat completion response."""
    id: str = Field(default_factory=lambda: f"chatcmpl-{uuid.uuid4().hex[:12]}")
    object: str = "chat.completion"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: list[ChatCompletionChoice]
    usage: UsageInfo = Field(default_factory=UsageInfo)

    # Platform extensions
    system_fingerprint: str | None = None
    node_id: str | None = Field(default=None, description="GPU node that served the request")


class ChatCompletionStreamResponse(BaseModel):
    """OpenAI-compatible streaming chat completion response chunk."""
    id: str = Field(default_factory=lambda: f"chatcmpl-{uuid.uuid4().hex[:12]}")
    object: str = "chat.completion.chunk"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: list[ChatCompletionStreamChoice]


# ---------------------------------------------------------------------------
# Model Listing
# ---------------------------------------------------------------------------

class ModelInfo(BaseModel):
    """Information about an available model."""
    id: str
    object: str = "model"
    created: int = Field(default_factory=lambda: int(time.time()))
    owned_by: str = "llm-inference-platform"
    permission: list[dict[str, Any]] = Field(default_factory=list)

    # Platform extensions
    status: str = "ready"
    replicas: int = 1
    gpu_type: str | None = None
    max_context_length: int = 4096


class ModelListResponse(BaseModel):
    """Response for GET /v1/models."""
    object: str = "list"
    data: list[ModelInfo]


# ---------------------------------------------------------------------------
# Health & Error
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    version: str = "0.1.0"
    models_loaded: int = 0
    gpu_nodes: int = 0
    uptime_seconds: float = 0.0


class ErrorResponse(BaseModel):
    """API error response matching OpenAI format."""
    error: ErrorDetail


class ErrorDetail(BaseModel):
    """Error detail payload."""
    message: str
    type: str = "invalid_request_error"
    param: str | None = None
    code: str | None = None
