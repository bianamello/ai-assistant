"""Cliente simples para provedores compatíveis com OpenAI."""

import json
import os
import re
from typing import Any, Dict, Optional

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - depende do ambiente local.
    OpenAI = None


class LLMError(Exception):
    """Erro base para chamadas de LLM."""


class LLMUnavailableError(LLMError):
    """Sinaliza indisponibilidade do provedor de LLM."""


class LLMResponseFormatError(LLMError):
    """Sinaliza resposta inválida ao tentar obter JSON."""


class OpenAICompatibleLLMClient:
    """Implementa um cliente simples para APIs compatíveis com OpenAI."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        embedding_model: str = "text-embedding-3-small",
        base_url: str = "https://api.openai.com/v1",
        temperature: float = 0.2,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model = model
        self.embedding_model = embedding_model
        self.base_url = base_url
        self.temperature = temperature
        self.timeout = timeout
        self._client = None
        self._unavailability_reason = ""
        self._last_error_message = ""

        if not self.api_key:
            self._unavailability_reason = "OPENAI_API_KEY não configurada."
            return

        if OpenAI is None:
            self._unavailability_reason = "Pacote openai não instalado."
            return

        self._client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout,
        )

    @classmethod
    def from_env(cls) -> "OpenAICompatibleLLMClient":
        """Cria o cliente lendo as variáveis de ambiente do projeto."""
        return cls(
            api_key=os.getenv("OPENAI_API_KEY"),
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        )

    @property
    def is_available(self) -> bool:
        """Indica se a LLM está pronta para uso."""
        return self._client is not None

    @property
    def unavailability_reason(self) -> str:
        """Explica por que a LLM não está disponível."""
        return self._unavailability_reason or "LLM indisponível."

    @property
    def last_error_message(self) -> str:
        """Expõe o último erro conhecido em formato amigável."""
        return self._last_error_message or self.unavailability_reason

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        """Gera uma resposta textual simples."""
        if not self.is_available:
            self._last_error_message = self.unavailability_reason
            raise LLMUnavailableError(self.unavailability_reason)

        try:
            completion = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=self.temperature,
            )
        except Exception as exc:  # pragma: no cover - depende da API remota.
            friendly_message = self._build_friendly_error_message(exc)
            self._last_error_message = friendly_message
            raise LLMUnavailableError(friendly_message) from exc

        try:
            content = completion.choices[0].message.content
        except (AttributeError, IndexError) as exc:
            raise LLMResponseFormatError("A resposta da LLM não contém conteúdo.") from exc

        if not content:
            raise LLMResponseFormatError("A resposta da LLM veio vazia.")
        self._last_error_message = ""
        return content.strip()

    def generate_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """Solicita um JSON válido e converte a resposta para dict."""
        raw_text = self.generate_text(system_prompt=system_prompt, user_prompt=user_prompt)
        cleaned = self._strip_code_fences(raw_text)

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise LLMResponseFormatError("A resposta da LLM não retornou JSON válido.") from exc

    def generate_embedding(self, text: str) -> list:
        """Gera embedding para um texto."""
        embeddings = self.generate_embeddings([text])
        if not embeddings:
            raise LLMResponseFormatError("A resposta de embeddings veio vazia.")
        return embeddings[0]

    def generate_embeddings(self, texts: list) -> list:
        """Gera embeddings para uma lista de textos."""
        if not self.is_available:
            self._last_error_message = self.unavailability_reason
            raise LLMUnavailableError(self.unavailability_reason)
        if not texts:
            return []

        try:
            response = self._client.embeddings.create(
                model=self.embedding_model,
                input=texts,
            )
        except Exception as exc:  # pragma: no cover - depende da API remota.
            friendly_message = self._build_friendly_error_message(exc)
            self._last_error_message = friendly_message
            raise LLMUnavailableError(friendly_message) from exc

        try:
            embeddings = [item.embedding for item in response.data]
        except AttributeError as exc:
            raise LLMResponseFormatError("A resposta de embeddings não contém dados.") from exc

        if len(embeddings) != len(texts):
            raise LLMResponseFormatError("A quantidade de embeddings não corresponde aos textos.")
        self._last_error_message = ""
        return embeddings

    def _strip_code_fences(self, value: str) -> str:
        """Remove fences Markdown quando a LLM responde com bloco de código."""
        cleaned = value.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        return cleaned.strip()

    def _build_friendly_error_message(self, exc: Exception) -> str:
        """Traduz erros comuns da SDK para mensagens mais acionáveis."""
        raw_message = str(exc).strip()
        exception_name = exc.__class__.__name__
        lowered = raw_message.lower()

        if "insufficient_quota" in lowered or "exceeded your current quota" in lowered:
            return "quota insuficiente na API da OpenAI."
        if "invalid_api_key" in lowered or "incorrect api key" in lowered:
            return "chave de API inválida."
        if "model" in lowered and "does not exist" in lowered:
            return "modelo configurado indisponível ou sem acesso nesta conta."
        if "authentication" in lowered:
            return "falha de autenticação na API da OpenAI."
        if exception_name in {"APIConnectionError", "APITimeoutError"}:
            return "falha de conexão com a API da OpenAI."
        if "connection error" in lowered or "name or service not known" in lowered:
            return "falha de conexão com a API da OpenAI."
        if raw_message:
            return raw_message
        return "erro desconhecido ao chamar a API da OpenAI."
