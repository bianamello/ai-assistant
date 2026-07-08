"""Prompts para respostas baseadas em documentação interna."""


def build_document_answer_prompt(
    question: str,
    context: str,
    conversation_history: str,
) -> str:
    """Monta o prompt para respostas RAG baseadas em documentação interna."""
    return """
Responda à pergunta do usuário usando o contexto recuperado da documentação interna.
Use o histórico apenas para entender continuidade da conversa; não use histórico para inventar fatos.
Se o contexto não for suficiente, diga exatamente o que faltou.

Histórico da conversa:
{conversation_history}

Contexto recuperado:
{context}

Pergunta do usuário:
{question}
""".strip().format(
        conversation_history=conversation_history.strip(),
        context=context.strip(),
        question=question.strip(),
    )
