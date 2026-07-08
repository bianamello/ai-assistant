"""Testes para configuração do cliente de LLM."""

from app.llm import client as client_module
from app.llm.client import OpenAICompatibleLLMClient


class FakeOpenAI:
    """Double da SDK OpenAI para validar os parâmetros de inicialização."""

    instances = []

    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs
        self.__class__.instances.append(self)


def test_llm_client_usa_variaveis_de_ambiente_por_padrao(monkeypatch) -> None:
    FakeOpenAI.instances = []
    monkeypatch.setattr(client_module, "OpenAI", FakeOpenAI)
    monkeypatch.setenv("OPENAI_API_KEY", "env-key")
    monkeypatch.setenv("OPENAI_MODEL", "env-chat-model")
    monkeypatch.setenv("OPENAI_EMBEDDING_MODEL", "env-embedding-model")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://llm.example.test/v1")
    monkeypatch.setenv("OPENAI_TEMPERATURE", "0.4")
    monkeypatch.setenv("OPENAI_TIMEOUT", "45")

    client = OpenAICompatibleLLMClient()

    assert client.api_key == "env-key"
    assert client.model == "env-chat-model"
    assert client.embedding_model == "env-embedding-model"
    assert client.base_url == "https://llm.example.test/v1"
    assert client.temperature == 0.4
    assert client.timeout == 45.0
    assert FakeOpenAI.instances[0].kwargs == {
        "api_key": "env-key",
        "base_url": "https://llm.example.test/v1",
        "timeout": 45.0,
    }


def test_llm_client_fica_indisponivel_quando_env_obrigatoria_nao_existe(
    monkeypatch,
    ) -> None:
    FakeOpenAI.instances = []
    monkeypatch.setattr(client_module, "OpenAI", FakeOpenAI)
    monkeypatch.setattr(client_module, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_MODEL", "env-chat-model")
    monkeypatch.setenv("OPENAI_EMBEDDING_MODEL", "env-embedding-model")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://llm.example.test/v1")
    monkeypatch.setenv("OPENAI_TEMPERATURE", "0.4")
    monkeypatch.setenv("OPENAI_TIMEOUT", "45")

    client = OpenAICompatibleLLMClient()

    assert client.is_available is False
    assert "Configuração ausente no .env" in client.unavailability_reason
    assert "OPENAI_API_KEY" in client.unavailability_reason
    assert FakeOpenAI.instances == []


def test_llm_client_fica_indisponivel_quando_env_numerica_e_invalida(
    monkeypatch,
) -> None:
    FakeOpenAI.instances = []
    monkeypatch.setattr(client_module, "OpenAI", FakeOpenAI)
    monkeypatch.setenv("OPENAI_API_KEY", "env-key")
    monkeypatch.setenv("OPENAI_MODEL", "env-chat-model")
    monkeypatch.setenv("OPENAI_EMBEDDING_MODEL", "env-embedding-model")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://llm.example.test/v1")
    monkeypatch.setenv("OPENAI_TEMPERATURE", "temperatura")
    monkeypatch.setenv("OPENAI_TIMEOUT", "45")

    client = OpenAICompatibleLLMClient()

    assert client.is_available is False
    assert "Configuração inválida no .env" in client.unavailability_reason
    assert FakeOpenAI.instances == []
