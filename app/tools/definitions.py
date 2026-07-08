"""Tipos compartilhados para registrar e executar tools."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Tuple

from app.assistant.result import AssistantResult


@dataclass
class ToolContext:
    """Contexto que uma tool recebe quando é executada pelo assistente."""

    question: str
    requester: str
    conversation_id: str
    conversation_history: str
    llm_client: Any
    tickets_path: Path
    get_vector_store: Callable[[], Any]


@dataclass
class ToolDefinition:
    """Descreve uma tool disponível para roteamento e execução."""

    name: str
    description: str
    execute: Callable[[ToolContext], AssistantResult]
    fallback_keywords: Tuple[str, ...] = field(default_factory=tuple)
    is_default: bool = False
