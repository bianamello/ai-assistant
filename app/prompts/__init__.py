"""Prompts usados pelo assistente."""

from app.prompts.documentation import build_document_answer_prompt
from app.prompts.system import SYSTEM_PROMPT
from app.prompts.tickets import (
    build_ticket_confirmation_prompt,
    build_ticket_generation_prompt,
)
from app.prompts.tool_routing import build_tool_routing_prompt

__all__ = [
    "SYSTEM_PROMPT",
    "build_document_answer_prompt",
    "build_ticket_confirmation_prompt",
    "build_ticket_generation_prompt",
    "build_tool_routing_prompt",
]
