"""Prompt para escolha de tool pelo roteador."""


def build_tool_routing_prompt(
    question: str,
    conversation_history: str,
    tools_description: str,
) -> str:
    """Monta o prompt para a LLM escolher uma tool disponível."""
    return """
Escolha a melhor tool para atender a mensagem do usuário.
Use apenas uma das tools listadas. Não invente nomes de tools.
Responda apenas em JSON válido com o formato:
{{
  "tool_name": "<nome exato da tool>",
  "reason": "<motivo breve da escolha>"
}}

Tools disponíveis:
{tools_description}

Histórico da conversa:
{conversation_history}

Mensagem do usuário:
{question}
""".strip().format(
        tools_description=tools_description.strip(),
        conversation_history=conversation_history.strip(),
        question=question.strip(),
    )
