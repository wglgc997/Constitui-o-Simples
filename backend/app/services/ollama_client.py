"""Cliente responsavel pela comunicacao com o Ollama."""

import httpx

from app.core.config import Settings, settings


class OllamaError(Exception):
    """Erro base da integracao com o Ollama."""


class OllamaConfigurationError(OllamaError):
    """Erro de configuracao do Ollama."""


class OllamaConnectionError(OllamaError):
    """Erro de comunicacao com o Ollama."""


class OllamaResponseError(OllamaError):
    """Resposta invalida ou incompleta do Ollama."""


class OllamaClient:
    """Cliente HTTP para inferencia local."""

    def __init__(self, config: Settings = settings) -> None:
        self._config = config
        self._base_url = config.OLLAMA_BASE_URL
        self._model = config.OLLAMA_MODEL
        self._timeout = config.OLLAMA_TIMEOUT

    def _request(
        self,
        method: str,
        endpoint: str,
        payload: dict | None = None,
    ) -> dict:
        """Executa uma requisicao HTTP ao Ollama."""

        url = f"{self._base_url}{endpoint}"

        try:
            response = httpx.request(
                method=method,
                url=url,
                json=payload,
                timeout=self._timeout,
                follow_redirects=False,
                trust_env=False,
            )

            response.raise_for_status()

        except httpx.TimeoutException as exc:
            raise OllamaConnectionError(
                "Tempo limite de comunicacao com o Ollama excedido."
            ) from exc

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code

            if status_code == 404:
                raise OllamaConfigurationError(
                    "Modelo ou recurso do Ollama nao encontrado."
                ) from exc

            raise OllamaResponseError(
                f"O Ollama retornou erro HTTP {status_code}."
            ) from exc

        except httpx.RequestError as exc:
            raise OllamaConnectionError(
                "Nao foi possivel comunicar com o Ollama."
            ) from exc

        try:
            data = response.json()

        except ValueError:
            raise OllamaResponseError("O Ollama retornou uma resposta JSON invalida.")

        if not isinstance(data, dict):
            raise OllamaResponseError("Formato de resposta do Ollama invalido.")

        if "error" in data:
            raise OllamaResponseError(
                "O Ollama retornou um erro durante o processamento."
            )

        return data

    def health_check(self) -> bool:
        """Verifica se a API do Ollama esta acessivel."""

        self._request("GET", "/api/version")

        return True

    def validate_model(self) -> None:
        """Verifica se o modelo configurado esta instalado."""

        data = self._request("GET", "/api/tags")

        models = data.get("models")

        if not isinstance(models, list):
            raise OllamaResponseError("Lista de modelos do Ollama invalida.")

        installed_models = {
            model.get("name")
            for model in models
            if isinstance(model, dict) and isinstance(model.get("name"), str)
        }

        if self._model not in installed_models:
            raise OllamaConfigurationError(
                f"Modelo Ollama nao instalado: {self._model}"
            )

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        output_schema: dict | None = None,
    ) -> str:
        """Gera conteudo ulocal com suporte a Structured Outputs."""

        if not system_prompt.strip():
            raise ValueError("System prompt obrigatorio.")

        if not user_prompt.strip():
            raise ValueError("User prompt obrigatorio.")

        self.validate_model()

        payload = {
            "model": self._model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            "format": output_schema if output_schema is not None else "json",
            "stream": False,
            "think": self._config.OLLAMA_THINK,
            "options": {
                "temperature": self._config.OLLAMA_TEMPERATURE,
                "num_ctx": self._config.OLLAMA_NUM_CTX,
                "num_predict": self._config.OLLAMA_NUM_PREDICT,
            },
        }

        data = self._request(
            "POST",
            "/api/chat",
            payload,
        )

        if data.get("done") is not True:
            raise OllamaResponseError("A geracao do Ollama nao foi concluida.")

        if data.get("done_reason") != "stop":
            raise OllamaResponseError("Resposta do Ollama incompleta ou truncada")

        message = data.get("message")

        if not isinstance(message, dict):
            raise OllamaResponseError("Mensagem retornada pelo Ollama invalida.")

        content = message.get("content")

        if not isinstance(content, str) or not content.strip():
            raise OllamaResponseError(
                "O Ollama retornou um conteudo vazio ou invalido."
            )

        return content.strip()
