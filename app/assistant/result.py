"""Tipos de saída do assistente."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class AssistantResult:
    """Representa a saída estruturada do assistente."""

    answer: str
    source: str
    tool_used: Optional[str] = None
    used_llm: bool = False
    ticket_id: Optional[str] = None
    conversation_id: str = "default"
    routing_reason: str = ""
    routing_used_llm: bool = False
    routing_fallback: bool = False
    source_documents: List[str] = field(default_factory=list)
    raw_tool_result: Dict[str, Any] = field(default_factory=dict)

    def format_output(self) -> str:
        """Retorna o formato final padronizado para a CLI."""
        return "Resposta: {answer}\nFonte: {source}".format(
            answer=self.answer.strip(),
            source=self.source.strip(),
        )
