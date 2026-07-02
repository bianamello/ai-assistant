"""Memória simples em memória por conversa."""

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class ConversationTurn:
    """Representa um turno de conversa."""

    user: str
    assistant: str


class ConversationMemory:
    """Armazena histórico curto por conversation_id durante o processo atual."""

    def __init__(self, max_turns: int = 6) -> None:
        self.max_turns = max_turns
        self._history: Dict[str, List[ConversationTurn]] = {}

    def get_history(self, conversation_id: str) -> List[ConversationTurn]:
        """Retorna uma cópia do histórico da conversa."""
        return list(self._history.get(conversation_id, []))

    def append_turn(self, conversation_id: str, user: str, assistant: str) -> None:
        """Adiciona um turno e mantém apenas os últimos N turnos."""
        turns = self._history.setdefault(conversation_id, [])
        turns.append(ConversationTurn(user=user, assistant=assistant))
        if len(turns) > self.max_turns:
            self._history[conversation_id] = turns[-self.max_turns :]

    def format_history(self, conversation_id: str) -> str:
        """Formata o histórico para uso em prompts."""
        turns = self.get_history(conversation_id)
        if not turns:
            return "Sem histórico anterior nesta conversa."

        lines = []
        for index, turn in enumerate(turns, start=1):
            lines.append("Turno {index}".format(index=index))
            lines.append("Usuário: {text}".format(text=turn.user))
            lines.append("Assistente: {text}".format(text=turn.assistant))
        return "\n".join(lines)
