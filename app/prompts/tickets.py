"""Prompts para criação e confirmação de tickets."""


def build_ticket_generation_prompt(
    question: str,
    requester: str,
    conversation_history: str,
) -> str:
    """Monta o prompt para geração estruturada do ticket."""
    return """
Você recebeu uma solicitação de suporte interno.
Gere um título curto e uma descrição objetiva para registrar o ticket.
Use a mensagem atual e, se útil, o histórico da conversa.
Responda apenas em JSON válido com o formato:
{{
  "subject": "<título curto e claro>",
  "description": "<descrição objetiva com contexto suficiente para suporte>"
}}

Solicitante:
{requester}

Histórico da conversa:
{conversation_history}

Mensagem atual do usuário:
{question}
""".strip().format(
        requester=requester.strip(),
        conversation_history=conversation_history.strip(),
        question=question.strip(),
    )


def build_ticket_confirmation_prompt(
    ticket_id: str,
    requester: str,
    status: str,
    subject: str,
) -> str:
    """Monta o prompt para resposta final após criar um ticket."""
    return """
Você recebeu os dados de um ticket já criado.
Responda ao usuário confirmando a abertura do chamado, informando ID, status e assunto.
Seja breve e direto.

Dados do ticket:
- ID: {ticket_id}
- Solicitante: {requester}
- Status: {status}
- Assunto: {subject}
""".strip().format(
        ticket_id=ticket_id,
        requester=requester,
        status=status,
        subject=subject,
    )
