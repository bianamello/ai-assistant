"""Registro das tools disponíveis para o assistente."""

from dataclasses import asdict
from typing import List, Optional

from app.assistant.result import AssistantResult
from app.llm.client import LLMError
from app.prompts.system import SYSTEM_PROMPT
from app.prompts.tickets import (
    build_ticket_confirmation_prompt,
    build_ticket_generation_prompt,
)
from app.tools.abrir_solicitacao_suporte_mock import abrir_solicitacao_suporte_mock
from app.tools.buscar_documentacao import buscar_documentacao
from app.tools.definitions import ToolContext, ToolDefinition


SUPPORT_TICKET_KEYWORDS = (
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


def get_available_tools() -> List[ToolDefinition]:
    """Retorna as tools registradas para o assistente."""
    return [
        ToolDefinition(
            name="buscar_documentacao",
            description=(
                "Use para responder perguntas sobre documentação interna, "
                "boas práticas, testes, CI/CD e procedimentos do time."
            ),
            execute=execute_documentation_tool,
            is_default=True,
        ),
        ToolDefinition(
            name="abrir_solicitacao_suporte_mock",
            description=(
                "Use quando o usuário quiser abrir, criar ou registrar um "
                "ticket/chamado/solicitação de suporte."
            ),
            execute=execute_ticket_tool,
            fallback_keywords=SUPPORT_TICKET_KEYWORDS,
        ),
    ]


def execute_documentation_tool(context: ToolContext) -> AssistantResult:
    """Executa a tool de documentação e converte o resultado para AssistantResult."""
    if not _llm_available(context.llm_client):
        return AssistantResult(
            answer=_build_llm_error_answer(
                context.llm_client,
                "Não consegui consultar a documentação interna porque a LLM ou os embeddings estão indisponíveis.",
            ),
            source="LLM indisponível",
            tool_used="buscar_documentacao",
            conversation_id=context.conversation_id,
        )

    try:
        search_result = buscar_documentacao(
            question=context.question,
            llm_client=context.llm_client,
            vector_store=context.get_vector_store(),
            conversation_history=context.conversation_history,
        )
    except LLMError as exc:
        return AssistantResult(
            answer=_build_llm_error_answer(
                context.llm_client,
                "Não consegui consultar a documentação interna porque a LLM ou os embeddings estão indisponíveis.",
                exc,
            ),
            source="LLM indisponível",
            tool_used="buscar_documentacao",
            conversation_id=context.conversation_id,
        )
    except RuntimeError as exc:
        return AssistantResult(
            answer="Não consegui acessar o banco vetorial. Motivo: {detail}".format(
                detail=str(exc)
            ),
            source="buscar_documentacao",
            tool_used="buscar_documentacao",
            conversation_id=context.conversation_id,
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
        conversation_id=context.conversation_id,
        source_documents=search_result.source_documents,
        raw_tool_result=asdict(search_result),
    )


def execute_ticket_tool(context: ToolContext) -> AssistantResult:
    """Executa a tool de criação de ticket mock."""
    subject = _default_ticket_subject(context.question)
    description = context.question
    used_llm = False

    if _llm_available(context.llm_client):
        try:
            payload = context.llm_client.generate_json(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=build_ticket_generation_prompt(
                    question=context.question,
                    requester=context.requester,
                    conversation_history=context.conversation_history,
                ),
            )
            subject = _coerce_non_empty_text(payload.get("subject"), subject)
            description = _coerce_non_empty_text(
                payload.get("description"),
                description,
            )
            used_llm = True
        except LLMError:
            pass

    ticket = abrir_solicitacao_suporte_mock(
        requester=context.requester,
        subject=subject,
        description=description,
        tickets_path=context.tickets_path,
    )
    fallback_answer = (
        "Solicitação {ticket_id} criada com sucesso. Status atual: {status}. "
        "Assunto registrado: {subject}."
    ).format(
        ticket_id=ticket.id,
        status=ticket.status,
        subject=ticket.subject,
    )

    if _llm_available(context.llm_client):
        try:
            answer = context.llm_client.generate_text(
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
                conversation_id=context.conversation_id,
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
        conversation_id=context.conversation_id,
        raw_tool_result={"ticket": asdict(ticket)},
    )


def _llm_available(llm_client) -> bool:
    return bool(getattr(llm_client, "is_available", False))


def _llm_error_detail(llm_client, exc: Optional[Exception] = None) -> str:
    if exc is not None:
        detail = str(exc).strip()
        if detail:
            return detail
    detail = str(getattr(llm_client, "last_error_message", "")).strip()
    if detail:
        return detail
    detail = str(getattr(llm_client, "unavailability_reason", "")).strip()
    if detail:
        return detail
    return "motivo não identificado."


def _build_llm_error_answer(
    llm_client,
    prefix: str,
    exc: Optional[Exception] = None,
) -> str:
    return "{prefix} Motivo: {detail}".format(
        prefix=prefix,
        detail=_llm_error_detail(llm_client, exc),
    )


def _default_ticket_subject(question: str) -> str:
    trimmed_question = question.strip().rstrip("?.!")
    if len(trimmed_question) <= 80:
        return trimmed_question
    return "{prefix}...".format(prefix=trimmed_question[:77])


def _coerce_non_empty_text(value, fallback: str) -> str:
    text = str(value or "").strip()
    return text or fallback
