"""Testes para a criação de tickets mock."""

import json

from app.tools.abrir_solicitacao_suporte_mock import abrir_solicitacao_suporte_mock


def test_cria_ticket_com_id_sequencial(tmp_path) -> None:
    tickets_path = tmp_path / "mock_tickets.json"
    tickets_path.write_text("[]\n", encoding="utf-8")

    first_ticket = abrir_solicitacao_suporte_mock(
        requester="fabiana",
        subject="Falha no pipeline",
        description="A etapa de testes está quebrando.",
        tickets_path=tickets_path,
    )
    second_ticket = abrir_solicitacao_suporte_mock(
        requester="fabiana",
        subject="Cobertura baixa",
        description="Cobertura caiu abaixo do mínimo.",
        tickets_path=tickets_path,
    )

    payload = json.loads(tickets_path.read_text(encoding="utf-8"))
    assert first_ticket.id == "TCK-0001"
    assert second_ticket.id == "TCK-0002"
    assert len(payload) == 2
    assert payload[1]["subject"] == "Cobertura baixa"


def test_ignora_registros_malformados_no_arquivo_de_tickets(tmp_path) -> None:
    tickets_path = tmp_path / "mock_tickets.json"
    tickets_path.write_text("[{}]\n", encoding="utf-8")

    ticket = abrir_solicitacao_suporte_mock(
        requester="fabiana",
        subject="Falha no pipeline",
        description="A etapa de testes está quebrando.",
        tickets_path=tickets_path,
    )

    payload = json.loads(tickets_path.read_text(encoding="utf-8"))
    assert ticket.id == "TCK-0001"
    assert payload == [
        {
            "id": "TCK-0001",
            "requester": "fabiana",
            "subject": "Falha no pipeline",
            "description": "A etapa de testes está quebrando.",
            "status": "aberto",
            "created_at": ticket.created_at,
        }
    ]
