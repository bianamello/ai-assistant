"""Roteamento de tools do assistente."""

from dataclasses import dataclass
from typing import Iterable, List, Optional

from app.llm.client import LLMError
from app.prompts.system import SYSTEM_PROMPT
from app.prompts.tool_routing import build_tool_routing_prompt
from app.tools.definitions import ToolDefinition
from app.utils.text import contains_any_phrase


@dataclass
class ToolChoice:
    """Representa a decisão de roteamento para uma tool."""

    tool: ToolDefinition
    reason: str
    used_llm: bool = False
    fallback: bool = False


class ToolRouter:
    """Escolhe uma tool usando LLM e fallback determinístico."""

    def __init__(self, llm_client) -> None:
        self.llm_client = llm_client

    def choose_tool(
        self,
        question: str,
        tools: Iterable[ToolDefinition],
        conversation_history: str = "",
    ) -> ToolChoice:
        """Escolhe uma tool entre as disponíveis."""
        available_tools = list(tools)
        if not available_tools:
            raise RuntimeError("Nenhuma tool registrada para o assistente.")

        if self._llm_available():
            try:
                payload = self.llm_client.generate_json(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=build_tool_routing_prompt(
                        question=question,
                        conversation_history=conversation_history,
                        tools_description=self._format_tools(available_tools),
                    ),
                )
                tool_name = str(payload.get("tool_name", "")).strip()
                reason = str(payload.get("reason", "")).strip()
                tool = self._find_tool_by_name(available_tools, tool_name)
                if tool is not None:
                    return ToolChoice(
                        tool=tool,
                        reason=reason or "Tool escolhida pela LLM.",
                        used_llm=True,
                        fallback=False,
                    )
                return self._choose_fallback_tool(
                    question=question,
                    tools=available_tools,
                    reason="LLM escolheu uma tool inexistente: {tool_name}.".format(
                        tool_name=tool_name or "<vazio>"
                    ),
                )
            except LLMError as exc:
                return self._choose_fallback_tool(
                    question=question,
                    tools=available_tools,
                    reason="LLM indisponível para roteamento: {detail}".format(
                        detail=str(exc).strip() or "motivo não identificado."
                    ),
                )

        return self._choose_fallback_tool(
            question=question,
            tools=available_tools,
            reason="LLM indisponível para roteamento.",
        )

    def _choose_fallback_tool(
        self,
        question: str,
        tools: List[ToolDefinition],
        reason: str,
    ) -> ToolChoice:
        for tool in tools:
            if tool.fallback_keywords and contains_any_phrase(
                question,
                tool.fallback_keywords,
            ):
                return ToolChoice(
                    tool=tool,
                    reason="{reason} Fallback por palavra-chave.".format(reason=reason),
                    used_llm=False,
                    fallback=True,
                )

        default_tool = self._find_default_tool(tools)
        return ToolChoice(
            tool=default_tool,
            reason="{reason} Fallback para tool padrão.".format(reason=reason),
            used_llm=False,
            fallback=True,
        )

    def _llm_available(self) -> bool:
        return bool(getattr(self.llm_client, "is_available", False))

    def _format_tools(self, tools: List[ToolDefinition]) -> str:
        lines = []
        for tool in tools:
            lines.append(
                "- {name}: {description}".format(
                    name=tool.name,
                    description=tool.description,
                )
            )
        return "\n".join(lines)

    def _find_tool_by_name(
        self,
        tools: List[ToolDefinition],
        tool_name: str,
    ) -> Optional[ToolDefinition]:
        for tool in tools:
            if tool.name == tool_name:
                return tool
        return None

    def _find_default_tool(self, tools: List[ToolDefinition]) -> ToolDefinition:
        for tool in tools:
            if tool.is_default:
                return tool
        return tools[0]
