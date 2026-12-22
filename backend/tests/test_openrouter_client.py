"""Testes unitarios do cliente OpenRouter."""

from unittest.mock import Mock

import httpx
import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.services.openrouter_client import (
    OpenRouterClient,
    OpenRouterConfigurationError,
    OpenRouterError,
    OpenRouterRateLimitError,
)

MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
FAKE_KEY = "fake-test-api-key"


@pytest.fixture
def config():
    """Configuracoes isoladas para os testes."""

    return Settings(
        _env_file=None,
        DATABASE_URL="postgresql+psycopg://test:test@localhost/test",
        OPENROUTER_API_KEY=FAKE_KEY,
        OPENROUTER_MODEL=MODEL,
        OPENROUTER_BASE_URL="https://openrouter.ai/api/v1",
        OPENROUTER_TIMEOUT=120,
        AI_GENERATION_ENABLED=True,
    )


@pytest.fixture
def client(config):
    """Instancia do cliente para testes."""

    return OpenRouterClient(config)


@pytest.fixture(autouse=True)
def mock_request(monkeypatch):
    """Impede chamadas HTTP reais durante os testes."""

    mocked = Mock(side_effect=AssertionError("Chamada HTTP nao configurada."))
    monkeypatch.setattr(httpx, "request", mocked)

    return mocked


def make_response(status=200, data=None):
    """Cria uma resposta HTTP simulada."""

    return httpx.Response(
        status_code=status,
        json=data if data is not None else {},
        request=httpx.Request(
            "GET",
            "https://openrouter.ai/api/v1/models",
        ),
    )


def free_catalog():
    """Catalogo contendo um modelo gratuito."""

    return {
        "data": [
            {
                "id": MODEL,
                "pricing": {
                    "prompt": "0",
                    "completion": "0",
                    "request": "0",
                },
            }
        ]
    }


def completion_response(content="Resposta de teste", reason="stop"):
    """Resposta simulada de geracao."""

    return {
        "choices": [
            {
                "message": {"content": content},
                "finish_reason": reason,
            }
        ]
    }


# CT-01 — Ausencia de API Key
@pytest.mark.parametrize("key", [None, ""])
def test_missing_api_key(config, key):
    config = (
        config.model_copy(update={"OPENROUTER_API_KEY": None})
        if key is None
        else Settings(
            _env_file=None,
            DATABASE_URL=config.DATABASE_URL,
            OPENROUTER_API_KEY=key,
            OPENROUTER_MODEL=MODEL,
        )
    )

    with pytest.raises(OpenRouterConfigurationError):
        OpenRouterClient(config)


# CT-02 — Bloqueio de modelos pagos
def test_paid_model_rejected(config):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            DATABASE_URL=config.DATABASE_URL,
            OPENROUTER_MODEL="openai/gpt-4o",
        )


def test_client_rejects_paid_model(config):
    invalid_config = config.model_copy(update={"OPENROUTER_MODEL": "openai/gpt-4o"})

    with pytest.raises(OpenRouterConfigurationError):
        OpenRouterClient(invalid_config)


# CT-03 — Modelo gratuito permitido
def test_free_model(client, mock_request):
    mock_request.side_effect = None
    mock_request.return_value = make_response(data=free_catalog())

    client.validate_model()

    mock_request.assert_called_once()


# CT-04 — Modelo indisponivel
def test_model_not_found(client, mock_request):
    mock_request.side_effect = None
    mock_request.return_value = make_response(data={"data": []})

    with pytest.raises(OpenRouterConfigurationError):
        client.validate_model()


# CT-05 — Timeout
def test_timeout(client, mock_request):
    mock_request.side_effect = httpx.ReadTimeout("Timeout simulado")

    with pytest.raises(OpenRouterError, match="Tempo limite"):
        client.validate_model()


# CT-06 e CT-08 — Erros HTTP
@pytest.mark.parametrize(
    "status",
    [400, 401, 402, 403, 404, 500, 503],
)
def test_http_errors(client, mock_request, status):
    mock_request.side_effect = None
    mock_request.return_value = make_response(status=status)

    with pytest.raises(OpenRouterError):
        client.validate_model()


# CT-07 — Rate limit
def test_rate_limit(client, mock_request):
    mock_request.side_effect = None
    mock_request.return_value = make_response(status=429)

    with pytest.raises(OpenRouterRateLimitError):
        client.validate_model()


# CT-09 — JSON invalido
def test_invalid_json(client, mock_request):
    mock_request.side_effect = None
    mock_request.return_value = httpx.Response(
        200,
        content=b"invalid json",
        request=httpx.Request(
            "GET",
            "https://openrouter.ai/api/v1/models",
        ),
    )

    with pytest.raises(OpenRouterError, match="JSON invalida"):
        client.validate_model()


# CT-10 — Resposta vazia
@pytest.mark.parametrize("content", ["", " ", None])
def test_empty_response(client, mock_request, content):
    mock_request.side_effect = [
        make_response(data=free_catalog()),
        make_response(data=completion_response(content)),
    ]

    with pytest.raises(OpenRouterError, match="resposta vazia"):
        client.generate("Sistema", "Usuario")


# CT-11 — Geracao desabilitada
def test_generation_disabled(config, mock_request):
    disabled_config = config.model_copy(update={"AI_GENERATION_ENABLED": False})

    client = OpenRouterClient(disabled_config)

    with pytest.raises(OpenRouterConfigurationError):
        client.generate("Sistema", "Usuario")

    mock_request.assert_not_called()


# CT-12 — Geracao bem-sucedida
def test_successful_generation(client, mock_request):
    mock_request.side_effect = [
        make_response(data=free_catalog()),
        make_response(data=completion_response("  Resposta valida  ")),
    ]

    result = client.generate("Sistema", "Usuario")

    assert result == "Resposta valida"
    assert mock_request.call_count == 2


# CT-13 — Protecao das credenciais
def test_credentials_not_exposed(client, mock_request):
    mock_request.side_effect = None
    mock_request.return_value = make_response(
        status=401,
        data={"error": FAKE_KEY},
    )

    with pytest.raises(OpenRouterError) as exc:
        client.validate_model()

    assert FAKE_KEY not in str(exc.value)
    assert FAKE_KEY not in repr(exc.value)


# CT-14 — Protecao contra custos
def test_cost_protection(client, mock_request):
    mock_request.side_effect = [
        make_response(data=free_catalog()),
        make_response(data=completion_response()),
    ]

    client.generate("Sistema", "Usuario")

    request = mock_request.call_args_list[1].kwargs
    payload = request["json"]

    assert request["method"] == "POST"
    assert request["follow_redirects"] is False
    assert payload["model"] == MODEL
    assert payload["provider"]["allow_fallbacks"] is False
    assert payload["provider"]["max_price"]["prompt"] == 0
    assert payload["provider"]["max_price"]["completion"] == 0


# CT-15 — Geracao incompleta
@pytest.mark.parametrize(
    "reason",
    ["length", "error", "content_filter", None],
)
def test_incomplete_generation(client, mock_request, reason):
    mock_request.side_effect = [
        make_response(data=free_catalog()),
        make_response(data=completion_response(reason=reason)),
    ]

    with pytest.raises(OpenRouterError, match="incompleta"):
        client.generate("Sistema", "Usuario")


# CT-16 — Precos invalidos ou diferentes de zero
@pytest.mark.parametrize(
    "pricing",
    [
        {"prompt": "0.01", "completion": "0"},
        {"prompt": "0", "completion": "0.01"},
        {"prompt": "invalid", "completion": "0"},
        {"prompt": "0"},
        {},
        None,
    ],
)
def test_invalid_pricing(client, mock_request, pricing):
    mock_request.side_effect = None
    mock_request.return_value = make_response(
        data={
            "data": [
                {
                    "id": MODEL,
                    "pricing": pricing,
                }
            ]
        }
    )

    with pytest.raises(OpenRouterConfigurationError):
        client.generate("Sistema", "Usuario")

    assert mock_request.call_count == 1


# CT-17 — Falha de conexao
def test_connection_error(client, mock_request):
    mock_request.side_effect = httpx.ConnectError("Falha de conexao simulada")

    with pytest.raises(OpenRouterError, match="comunicacao"):
        client.validate_model()


# CT-18 — Estrutura de resposta invalida
def test_invalid_response_structure(client, mock_request):
    mock_request.side_effect = [
        make_response(data=free_catalog()),
        make_response(data={"choices": []}),
    ]

    with pytest.raises(OpenRouterError, match="Estrutura"):
        client.generate("Sistema", "Usuario")


# CT-19 — Resposta inesperada do OpenRouter
@pytest.mark.parametrize(
    "data",
    [
        [],
        "unexpected response",
        {"error": {"message": "Internal error"}},
    ],
)
def test_unexpected_response(client, mock_request, data):
    mock_request.side_effect = None
    mock_request.return_value = make_response(data=data)

    with pytest.raises(
        OpenRouterError,
        match="Resposta inesperada",
    ):
        client.validate_model()


# CT-20 — Catalogo de modelos invalido
@pytest.mark.parametrize(
    "data",
    [
        {},
        {"data": None},
        {"data": {}},
    ],
)
def test_invalid_catalog(client, mock_request, data):
    mock_request.side_effect = None
    mock_request.return_value = make_response(data=data)

    with pytest.raises(
        OpenRouterError,
        match="Catalogo de modelos invalido",
    ):
        client.validate_model()


# CT-21 — Ignorar elementos invalidos do catalogo
def test_ignore_invalid_catalog_entries(client, mock_request):
    catalog = free_catalog()

    catalog["data"] = [
        None,
        "invalid model",
        123,
        *catalog["data"],
    ]

    mock_request.side_effect = None
    mock_request.return_value = make_response(data=catalog)

    client.validate_model()

    mock_request.assert_called_once()


# CT-22 — Ignorar modelos diferentes do configurado
def test_ignore_other_models(client, mock_request):
    catalog = free_catalog()

    catalog["data"].insert(
        0,
        {
            "id": "openai/gpt-4o",
            "pricing": {
                "prompt": "0.01",
                "completion": "0.02",
            },
        },
    )

    mock_request.side_effect = None
    mock_request.return_value = make_response(data=catalog)

    client.validate_model()

    mock_request.assert_called_once()


def test_authorization_header_format():
    config = Settings(
        DATABASE_URL="postgresql://test:test@localhost/test",
        OPENROUTER_API_KEY="test-api-key",
    )

    client = OpenRouterClient(config=config)

    assert client._headers["Authorization"] == "Bearer test-api-key"
    assert client._headers["Content-Type"] == "application/json"
