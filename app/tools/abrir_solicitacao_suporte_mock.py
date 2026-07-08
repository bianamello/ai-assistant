"""Cria chamados fictícios em arquivo JSON local."""

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

from app.utils.files import read_json_file, write_json_file
from app.utils.time import utc_now_iso


@dataclass
class MockTicket:
    """Representa um ticket persistido em arquivo local."""

    id: str
    requester: str
    subject: str
    description: str
    status: str
    created_at: str


def abrir_solicitacao_suporte_mock(
    requester: str,
    subject: str,
    description: str,
    tickets_path: Path,
) -> MockTicket:
    """Salva um ticket de suporte fictício em JSON."""
    existing_tickets = _load_tickets(tickets_path)
    ticket = MockTicket(
        id=_generate_next_ticket_id(existing_tickets),
        requester=requester.strip() or "usuario_cli",
        subject=subject.strip(),
        description=description.strip(),
        status="aberto",
        created_at=utc_now_iso(),
    )
    payload = [asdict(item) for item in existing_tickets]
    payload.append(asdict(ticket))
    write_json_file(tickets_path, payload)
    return ticket


def _load_tickets(tickets_path: Path) -> List[MockTicket]:
    data = read_json_file(tickets_path, default=[])
    if not isinstance(data, list):
        return []

    tickets = []
    for item in data:
        if _is_valid_ticket_payload(item):
            tickets.append(MockTicket(**item))
    return tickets


def _is_valid_ticket_payload(item) -> bool:
    required_fields = {
        "id",
        "requester",
        "subject",
        "description",
        "status",
        "created_at",
    }
    return isinstance(item, dict) and required_fields.issubset(item.keys())


def _generate_next_ticket_id(existing_tickets: List[MockTicket]) -> str:
    if not existing_tickets:
        return "TCK-0001"

    highest_number = 0
    for ticket in existing_tickets:
        try:
            number = int(ticket.id.split("-")[1])
        except (IndexError, ValueError):
            continue
        highest_number = max(highest_number, number)
    return "TCK-{number:04d}".format(number=highest_number + 1)
