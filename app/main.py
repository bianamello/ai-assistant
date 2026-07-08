"""Entrada da CLI do assistente."""

import argparse
import os

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - depende do ambiente local.
    def load_dotenv(*args, **kwargs) -> None:
        """Fallback no-op quando python-dotenv não estiver instalado."""

        return None

from app.assistant.core import Assistant
from app.llm.client import OpenAICompatibleLLMClient
from app.utils.files import resolve_project_path


def build_parser() -> argparse.ArgumentParser:
    """Cria o parser de argumentos da CLI."""
    parser = argparse.ArgumentParser(
        description="Assistente de suporte interno para times de engenharia."
    )
    parser.add_argument(
        "--question",
        help="Pergunta a ser respondida pelo assistente.",
    )
    parser.add_argument(
        "--requester",
        help="Nome do solicitante para abertura de tickets.",
    )
    parser.add_argument(
        "--conversation-id",
        default="default",
        help="Identificador da conversa em memória durante o processo atual.",
    )
    return parser


def main() -> None:
    """Executa o fluxo principal da CLI."""
    load_dotenv(resolve_project_path(".env"))
    parser = build_parser()
    args = parser.parse_args()

    requester = args.requester or os.getenv("DEFAULT_REQUESTER", "usuario_cli")

    llm_client = OpenAICompatibleLLMClient.from_env()
    assistant = Assistant(llm_client=llm_client)

    if args.question:
        result = assistant.handle_question(
            question=args.question,
            requester=requester,
            conversation_id=args.conversation_id,
        )
        print(result.format_output())
        return

    print("Modo conversa iniciado. Digite 'sair' para encerrar.")
    while True:
        question = input("Você: ").strip()
        if question.lower() in {"sair", "exit", "quit"}:
            break
        result = assistant.handle_question(
            question=question,
            requester=requester,
            conversation_id=args.conversation_id,
        )
        print(result.format_output())


if __name__ == "__main__":
    main()
