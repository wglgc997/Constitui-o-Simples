"""Cliente HTTP para integracao com OpenRouter."""

from decimal import Decimal, InvalidOperation

import httpx

from app.core.config import Settings, settings


class OpenRouterError(Exception):
    """Erro integração com OpenRouter."""


class OpenRouterConfigurationError(OpenRouterError):
    """Configuracao invalida ou modelo nao permitido."""


class OpenRouterRateLimitError(OpenRouterError):
    """Limite de requisições atingido."""


class OpenRouterClient:
    """Clente responsável pela comunicacao com OpenRouter."""

    def __init__(self, config: Settings = settings) -> None:
        self.config = config
        self.model = config.OPENROUTER_MODEL
        self.base_url = config.OPENROUTER_BASE_URL
        self.timeout = config.OPENROUTER_TIMEOUT

        if not config.OPENROUTER_API_KEY:
            raise OpenRouterConfigurationError("API Key do OpenRouter nao configurada.")

        if not self.model.endswith(":free"):
            raise OpenRouterConfigurationError(
                "Apenas modelos gratuitos sao permitidos."
            )

        self._headers = {
            "Authorization": f"Bearer {config.OPENROUTER_API_KEY.get_secret_value()}",
            "Content-Type": "application/json",
        }

    def _request(
        self,
        method: str,
        endpoint: str,
        payload: dict | None = None,
    ) -> dict:
        """Executa uma requisicao HTTP com tratamento de erros"""

        try:
            response = httpx.request(
                method=method,
                url=f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}",
                headers=self._headers,
                json=payload,
                timeout=self.timeout,
                follow_redirects=False,
            )

            response.raise_for_status()

        except httpx.TimeoutException:
            raise OpenRouterError("Tempo limite de req atigido.") from None

        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code

            if status == 429:
                raise OpenRouterRateLimitError("Limite de reqs atingidos.") from None

            message = {
                400: "Requisicao invalida",
                401: "API Key invalida ou expirada",
                402: "Créditos insuficientes",
                403: "Acesso negado",
                404: "Recurso ou modelo nao encontrado",
            }

            message = message.get(
                status,
                f"Erro HTTP do OpenRouter: {status}",
            )

            raise OpenRouterError(message) from None

        except httpx.RequestError:
            raise OpenRouterError("Falha de comunicacao com OpenRouter.") from None

        try:
            data = response.json()
        except ValueError:
            raise OpenRouterError("Resposta JSON invalida.") from None

        if not isinstance(data, dict) or "error" in data:
            raise OpenRouterError("Resposta inesperada do OpenRouter.")
        return data

    def validate_model(self) -> None:
        """Confirma disponibilidade e gratuidade do modelo."""

        data = self._request("GET", "models")
        models = data.get("data")

        if not isinstance(models, list):
            raise OpenRouterError("Catalogo de modelos invalido.")

        for model in models:
            if not isinstance(model, dict):
                continue

            if model.get("id") != self.model:
                continue

            pricing = model.get("pricing")

            if not isinstance(pricing, dict):
                raise OpenRouterConfigurationError("Precos do modelo indisponiveis.")

            required = {"prompt", "completion"}

            if not required.issubset(pricing):
                raise OpenRouterConfigurationError("Informacoes de precos incompletas.")

            try:
                is_free = all(Decimal(str(price)) == 0 for price in pricing.values())
            except (InvalidOperation, ValueError):
                is_free = False

            if not is_free:
                raise OpenRouterConfigurationError(
                    "Modelo possui custos ou precos invalidos."
                )

            return

        raise OpenRouterConfigurationError(
            "Modelo gratuito nao encontrado no catalogo."
        )

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        """Gera uma resposta textual utilizando modelo gratuito."""

        if not self.config.AI_GENERATION_ENABLED:
            raise OpenRouterConfigurationError("Geracao de conteudo desabilitada.")

        self.validate_model()

        payload = {
            "model": self.model,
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
            "temperature": 0.1,
            "stream": False,
            "provider": {
                "allow_fallbacks": False,
                "max_price": {
                    "prompt": 0,
                    "completion": 0,
                },
            },
        }

        data = self._request(
            "POST",
            "chat/completions",
            payload,
        )

        try:
            choice = data["choices"][0]
            content = choice["message"]["content"]

            if choice.get("finish_reason") != "stop":
                raise OpenRouterError("Geracao incompleta ou interrompida.")

        except (KeyError, IndexError, TypeError):
            raise OpenRouterError("Estrutura de resposta invalida.") from None

        if not isinstance(content, str) or not content.strip():
            raise OpenRouterError("Modelo retornou uma resposta vazia.")

        return content.strip()
