"""Orquestra o fluxo principal do assistente."""

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional
import os

from app.llm_client import LLMError, OpenAICompatibleLLMClient
from app.memory import ConversationMemory
from app.prompts import (
    SYSTEM_PROMPT,
    build_ticket_confirmation_prompt,
    build_ticket_generation_prompt,
)
from app.tools.abrir_solicitacao_suporte_mock import abrir_solicitacao_suporte_mock
from app.tools.buscar_documentacao import buscar_documentacao
from app.utils.files import resolve_project_path
from app.utils.text import contains_any_phrase
from app.vector_store import ChromaVectorStore


@dataclass
class AssistantResult:
    """Representa a saída estruturada do assistente."""

    answer: str
    source: str
    tool_used: Optional[str] = None
    used_llm: bool = False
    ticket_id: Optional[str] = None
    conversation_id: str = "default"
    source_documents: List[str] = field(default_factory=list)
    raw_tool_result: Dict[str, Any] = field(default_factory=dict)

    def format_output(self) -> str:
        """Retorna o formato final padronizado para a CLI."""
        return "Resposta: {answer}\nFonte: {source}".format(
            answer=self.answer.strip(),
            source=self.source.strip(),
        )


class Assistant:
    """Executa roteamento simples entre RAG documental e ticket mock."""

    TICKET_PHRASES = (
        "abrir chamado",
        "abrir ticket",
        "criar ticket",
        "criar chamado",
        "abra um chamado",
        "abra um ticket",
        "abra chamado",
        "abra ticket",
        "crie um chamado",
        "crie um ticket",
        "registrar solicitacao",
        "registrar solicitação",
        "abrir solicitacao",
        "abrir solicitação",
        "preciso de suporte",
        "abrir uma solicitacao",
        "abrir uma solicitação",
        "registrar uma solicitacao",
        "registrar uma solicitação",
        "registre uma solicitacao",
        "registre uma solicitação",
        "registre um chamado",
        "registre um ticket",
        "solicitacao de suporte",
        "solicitação de suporte",
        "preciso registrar",
    )

    def __init__(
        self,
        llm_client: Optional[Any] = None,
        vector_store: Optional[Any] = None,
        tickets_path: Optional[Path] = None,
        memory: Optional[ConversationMemory] = None,
        default_requester: Optional[str] = None,
    ) -> None:
        self.llm_client = llm_client or OpenAICompatibleLLMClient.from_env()
        self._vector_store = vector_store
        self.tickets_path = Path(
            tickets_path or resolve_project_path("data", "mock_tickets.json")
        )
        self.memory = memory or ConversationMemory()
        self.default_requester = default_requester or os.getenv(
            "DEFAULT_REQUESTER", "usuario_cli"
        )

    def handle_question(
        self,
        question: str,
        requester: Optional[str] = None,
        conversation_id: str = "default",
    ) -> AssistantResult:
        """Recebe a pergunta do usuário e executa a tool adequada."""
        cleaned_question = question.strip()
        resolved_conversation_id = conversation_id.strip() or "default"
        if not cleaned_question:
            return AssistantResult(
                answer="Envie uma pergunta para que eu possa ajudar.",
                source="entrada inválida",
                conversation_id=resolved_conversation_id,
            )

        if self._is_ticket_request(cleaned_question):
            result = self._handle_ticket_route(
                question=cleaned_question,
                requester=requester or self.default_requester,
                conversation_id=resolved_conversation_id,
            )
        else:
            result = self._handle_documentation_route(
                question=cleaned_question,
                conversation_id=resolved_conversation_id,
            )

        self.memory.append_turn(
            conversation_id=resolved_conversation_id,
            user=cleaned_question,
            assistant=result.answer,
        )
        return result

    def _is_ticket_request(self, question: str) -> bool:
        return contains_any_phrase(question, self.TICKET_PHRASES)

    def _handle_documentation_route(
        self,
        question: str,
        conversation_id: str,
    ) -> AssistantResult:
        if not self._llm_available():
            return AssistantResult(
                answer=self._build_llm_error_answer(
                    "Não consegui consultar a documentação interna porque a LLM ou os embeddings estão indisponíveis."
                ),
                source="LLM indisponível",
                tool_used="buscar_documentacao",
                conversation_id=conversation_id,
            )

        try:
            search_result = buscar_documentacao(
                question=question,
                llm_client=self.llm_client,
                vector_store=self._get_vector_store(),
                conversation_history=self.memory.format_history(conversation_id),
            )
        except LLMError as exc:
            return AssistantResult(
                answer=self._build_llm_error_answer(
                    "Não consegui consultar a documentação interna porque a LLM ou os embeddings estão indisponíveis.",
                    exc,
                ),
                source="LLM indisponível",
                tool_used="buscar_documentacao",
                conversation_id=conversation_id,
            )
        except RuntimeError as exc:
            return AssistantResult(
                answer="Não consegui acessar o banco vetorial. Motivo: {detail}".format(
                    detail=str(exc)
                ),
                source="buscar_documentacao",
                tool_used="buscar_documentacao",
                conversation_id=conversation_id,
            )

        source = (
            ", ".join(search_result.source_documents)
            if search_result.source_documents
            else "buscar_documentacao"
        )
        return AssistantResult(
            answer=search_result.answer,
            source=source,
            tool_used="buscar_documentacao",
            used_llm=search_result.used_llm,
            conversation_id=conversation_id,
            source_documents=search_result.source_documents,
            raw_tool_result=asdict(search_result),
        )

    def _handle_ticket_route(
        self,
        question: str,
        requester: str,
        conversation_id: str,
    ) -> AssistantResult:
        subject = self._default_ticket_subject(question)
        description = question
        used_llm = False
        history = self.memory.format_history(conversation_id)

        if self._llm_available():
            try:
                payload = self.llm_client.generate_json(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=build_ticket_generation_prompt(
                        question=question,
                        requester=requester,
                        conversation_history=history,
                    ),
                )
                subject = self._coerce_non_empty_text(payload.get("subject"), subject)
                description = self._coerce_non_empty_text(
                    payload.get("description"), description
                )
                used_llm = True
            except LLMError:
                pass

        ticket = abrir_solicitacao_suporte_mock(
            requester=requester,
            subject=subject,
            description=description,
            tickets_path=self.tickets_path,
        )
        fallback_answer = (
            "Solicitação {ticket_id} criada com sucesso. Status atual: {status}. "
            "Assunto registrado: {subject}."
        ).format(
            ticket_id=ticket.id,
            status=ticket.status,
            subject=ticket.subject,
        )

        if self._llm_available():
            try:
                answer = self.llm_client.generate_text(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=build_ticket_confirmation_prompt(
                        ticket_id=ticket.id,
                        requester=ticket.requester,
                        status=ticket.status,
                        subject=ticket.subject,
                    ),
                )
                return AssistantResult(
                    answer=answer,
                    source="abrir_solicitacao_suporte_mock",
                    tool_used="abrir_solicitacao_suporte_mock",
                    used_llm=True,
                    ticket_id=ticket.id,
                    conversation_id=conversation_id,
                    raw_tool_result={"ticket": asdict(ticket)},
                )
            except LLMError:
                pass

        return AssistantResult(
            answer=fallback_answer,
            source="abrir_solicitacao_suporte_mock",
            tool_used="abrir_solicitacao_suporte_mock",
            used_llm=used_llm,
            ticket_id=ticket.id,
            conversation_id=conversation_id,
            raw_tool_result={"ticket": asdict(ticket)},
        )

    def _llm_available(self) -> bool:
        return bool(getattr(self.llm_client, "is_available", False))

    def _get_vector_store(self):
        if self._vector_store is None:
            self._vector_store = ChromaVectorStore()
        return self._vector_store

    def _llm_error_detail(self, exc: Optional[Exception] = None) -> str:
        if exc is not None:
            detail = str(exc).strip()
            if detail:
                return detail
        detail = str(getattr(self.llm_client, "last_error_message", "")).strip()
        if detail:
            return detail
        detail = str(getattr(self.llm_client, "unavailability_reason", "")).strip()
        if detail:
            return detail
        return "motivo não identificado."

    def _build_llm_error_answer(
        self,
        prefix: str,
        exc: Optional[Exception] = None,
    ) -> str:
        return "{prefix} Motivo: {detail}".format(
            prefix=prefix,
            detail=self._llm_error_detail(exc),
        )

    def _default_ticket_subject(self, question: str) -> str:
        trimmed_question = question.strip().rstrip("?.!")
        if len(trimmed_question) <= 80:
            return trimmed_question
        return "{prefix}...".format(prefix=trimmed_question[:77])

    def _coerce_non_empty_text(self, value: Any, fallback: str) -> str:
        text = str(value or "").strip()
        return text or fallback
