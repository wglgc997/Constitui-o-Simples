"""Testes unitarios do cliente Ollama."""

import json
from unittest.mock import patch

import httpx
import pytest

from app.core.config import Settings
from app.schemas.ai_content import (
    ExplanationOutput,
    GlossaryOutput,
    PracticalExamplesOutput,
    ReviewOutput,
)
from app.services.ollama_client import (
    OllamaClient,
    OllamaConfigurationError,
    OllamaConnectionError,
    OllamaError,
    OllamaResponseError,
)


@pytest.fixture
def config():
    """Configuracao isolada para testes."""

    return Settings(
        _env_file=None,
        DATABASE_URL="postgresql://test:test@localhost/test",
        OLLAMA_BASE_URL="http://localhost:11434",
        OLLAMA_MODEL="qwen3:4b",
        OLLAMA_TIMEOUT=300,
        OLLAMA_TEMPERATURE=0.1,
        OLLAMA_NUM_CTX=8192,
        OLLAMA_NUM_PREDICT=2048,
        OLLAMA_THINK=False,
    )


@pytest.fixture
def client(config):
    """Instancia do cliente."""

    return OllamaClient(config)


def make_response(status_code=200, data=None, content=None):
    """Cria uma resposta HTTP simulada."""

    request = httpx.Request(
        "GET",
        "http://localhost:11434",
    )

    if content is not None:
        return httpx.Response(
            status_code,
            content=content,
            request=request,
        )

    return httpx.Response(
        status_code,
        json=data,
        request=request,
    )


def installed_models():
    """Resposta contendo o modelo instalado."""

    return {
        "models": [
            {"name": "qwen3:4b"},
        ]
    }


def valid_generation():
    """Resposta valida de geracao."""

    return {
        "done": True,
        "done_reason": "stop",
        "message": {
            "content": '{"status": "OK"}',
        },
    }


# Hierarquia de excecoes


@pytest.mark.parametrize(
    "exception",
    [
        OllamaConfigurationError,
        OllamaConnectionError,
        OllamaResponseError,
    ],
)
def test_exception_hierarchy(exception):
    assert issubclass(exception, OllamaError)


# Configuracao do cliente


def test_client_initialization(client, config):
    assert client._config is config
    assert client._base_url == config.OLLAMA_BASE_URL
    assert client._model == config.OLLAMA_MODEL
    assert client._timeout == config.OLLAMA_TIMEOUT


# Comunicacao HTTP


def test_request_success(client):
    response = make_response(
        data={"version": "test"},
    )

    with patch(
        "app.services.ollama_client.httpx.request",
        return_value=response,
    ) as mock_request:
        result = client._request("GET", "/api/version")

    assert result == {"version": "test"}

    mock_request.assert_called_once_with(
        method="GET",
        url="http://localhost:11434/api/version",
        json=None,
        timeout=300,
        follow_redirects=False,
        trust_env=False,
    )


def test_request_timeout(client):
    with (
        patch(
            "app.services.ollama_client.httpx.request",
            side_effect=httpx.ReadTimeout("timeout"),
        ),
        pytest.raises(OllamaConnectionError, match="Tempo limite"),
    ):
        client._request("GET", "/api/version")


def test_request_connection_error(client):
    with (
        patch(
            "app.services.ollama_client.httpx.request",
            side_effect=httpx.ConnectError("connection error"),
        ),
        pytest.raises(
            OllamaConnectionError,
            match="Nao foi possivel comunicar",
        ),
    ):
        client._request("GET", "/api/version")


def test_request_http_404(client):
    response = make_response(
        status_code=404,
        data={"error": "not found"},
    )

    with (
        patch(
            "app.services.ollama_client.httpx.request",
            return_value=response,
        ),
        pytest.raises(OllamaConfigurationError),
    ):
        client._request("GET", "/api/tags")


@pytest.mark.parametrize(
    "status_code",
    [301, 400, 401, 403, 429, 500, 502, 503],
)
def test_request_http_errors(client, status_code):
    response = make_response(
        status_code=status_code,
        data={"error": "http error"},
    )

    with (
        patch(
            "app.services.ollama_client.httpx.request",
            return_value=response,
        ),
        pytest.raises(
            OllamaResponseError,
            match=str(status_code),
        ),
    ):
        client._request("GET", "/api/version")


def test_request_invalid_json(client):
    response = make_response(
        content=b"invalid json",
    )

    with (
        patch(
            "app.services.ollama_client.httpx.request",
            return_value=response,
        ),
        pytest.raises(
            OllamaResponseError,
            match="JSON invalida",
        ),
    ):
        client._request("GET", "/api/version")


@pytest.mark.parametrize(
    "data",
    [[], "invalid", 123, True],
)
def test_request_invalid_response_type(client, data):
    response = make_response(data=data)

    with (
        patch(
            "app.services.ollama_client.httpx.request",
            return_value=response,
        ),
        pytest.raises(
            OllamaResponseError,
            match="Formato de resposta",
        ),
    ):
        client._request("GET", "/api/version")


def test_request_error_field(client):
    response = make_response(
        data={"error": "generation error"},
    )

    with (
        patch(
            "app.services.ollama_client.httpx.request",
            return_value=response,
        ),
        pytest.raises(
            OllamaResponseError,
            match="erro durante o processamento",
        ),
    ):
        client._request("POST", "/api/chat")


# Health check


def test_health_check_success(client):
    with patch.object(
        client,
        "_request",
        return_value={"version": "test"},
    ) as mock_request:
        assert client.health_check() is True

    mock_request.assert_called_once_with(
        "GET",
        "/api/version",
    )


def test_health_check_failure(client):
    with (
        patch.object(
            client,
            "_request",
            side_effect=OllamaConnectionError("offline"),
        ),
        pytest.raises(OllamaConnectionError),
    ):
        client.health_check()


# Validacao do modelo


def test_validate_model_success(client):
    with patch.object(
        client,
        "_request",
        return_value=installed_models(),
    ) as mock_request:
        assert client.validate_model() is None

    mock_request.assert_called_once_with(
        "GET",
        "/api/tags",
    )


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"models": None},
        {"models": "invalid"},
        {"models": {}},
        {"models": 123},
    ],
)
def test_validate_model_invalid_list(client, data):
    with (
        patch.object(
            client,
            "_request",
            return_value=data,
        ),
        pytest.raises(
            OllamaResponseError,
            match="Lista de modelos",
        ),
    ):
        client.validate_model()


@pytest.mark.parametrize(
    "models",
    [
        [],
        [{"name": "other-model:latest"}],
        [{"name": None}],
        [{"name": 123}],
        [{}],
        ["invalid"],
    ],
)
def test_validate_model_not_installed(client, models):
    with (
        patch.object(
            client,
            "_request",
            return_value={"models": models},
        ),
        pytest.raises(
            OllamaConfigurationError,
            match="Modelo Ollama nao instalado",
        ),
    ):
        client.validate_model()


def test_validate_model_mixed_entries(client):
    data = {
        "models": [
            None,
            {},
            {"name": 123},
            {"name": "other-model:latest"},
            {"name": "qwen3:4b"},
        ]
    }

    with patch.object(
        client,
        "_request",
        return_value=data,
    ):
        assert client.validate_model() is None


# Geracao de conteudo


@pytest.mark.parametrize("prompt", ["", " ", "\n", "\t"])
def test_generate_empty_system_prompt(client, prompt):
    with (
        patch.object(client, "_request") as mock_request,
        pytest.raises(ValueError, match="System prompt"),
    ):
        client.generate(prompt, "User prompt")

    mock_request.assert_not_called()


@pytest.mark.parametrize("prompt", ["", " ", "\n", "\t"])
def test_generate_empty_user_prompt(client, prompt):
    with (
        patch.object(client, "_request") as mock_request,
        pytest.raises(ValueError, match="User prompt"),
    ):
        client.generate("System prompt", prompt)

    mock_request.assert_not_called()


def test_generate_success(client):
    with patch.object(
        client,
        "_request",
        side_effect=[
            installed_models(),
            valid_generation(),
        ],
    ) as mock_request:
        result = client.generate(
            "System prompt",
            "User prompt",
        )

    assert json.loads(result) == {"status": "OK"}
    assert mock_request.call_count == 2

    assert mock_request.call_args_list[0].args == (
        "GET",
        "/api/tags",
    )

    method, endpoint, payload = mock_request.call_args.args

    assert method == "POST"
    assert endpoint == "/api/chat"

    assert payload == {
        "model": "qwen3:4b",
        "messages": [
            {
                "role": "system",
                "content": "System prompt",
            },
            {
                "role": "user",
                "content": "User prompt",
            },
        ],
        "format": "json",
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.1,
            "num_ctx": 8192,
            "num_predict": 2048,
        },
    }


def test_generate_model_unavailable(client):
    with (
        patch.object(
            client,
            "_request",
            return_value={"models": []},
        ) as mock_request,
        pytest.raises(OllamaConfigurationError),
    ):
        client.generate("System prompt", "User prompt")

    mock_request.assert_called_once_with(
        "GET",
        "/api/tags",
    )


@pytest.mark.parametrize(
    "done",
    [False, None, 0, 1, "true"],
)
def test_generate_not_completed(client, done):
    data = valid_generation()
    data["done"] = done

    with (
        patch.object(
            client,
            "_request",
            side_effect=[installed_models(), data],
        ),
        pytest.raises(
            OllamaResponseError,
            match="nao foi concluida",
        ),
    ):
        client.generate("System prompt", "User prompt")


@pytest.mark.parametrize(
    "reason",
    ["length", "error", None, ""],
)
def test_generate_invalid_done_reason(client, reason):
    data = valid_generation()
    data["done_reason"] = reason

    with (
        patch.object(
            client,
            "_request",
            side_effect=[installed_models(), data],
        ),
        pytest.raises(
            OllamaResponseError,
            match="incompleta ou truncada",
        ),
    ):
        client.generate("System prompt", "User prompt")


@pytest.mark.parametrize(
    "message",
    [None, [], "invalid", 123],
)
def test_generate_invalid_message(client, message):
    data = valid_generation()
    data["message"] = message

    with (
        patch.object(
            client,
            "_request",
            side_effect=[installed_models(), data],
        ),
        pytest.raises(
            OllamaResponseError,
            match="Mensagem retornada",
        ),
    ):
        client.generate("System prompt", "User prompt")


@pytest.mark.parametrize(
    "content",
    [None, "", " ", "\n", 123, [], {}],
)
def test_generate_invalid_content(client, content):
    data = valid_generation()
    data["message"]["content"] = content

    with (
        patch.object(
            client,
            "_request",
            side_effect=[installed_models(), data],
        ),
        pytest.raises(
            OllamaResponseError,
            match="conteudo vazio ou invalido",
        ),
    ):
        client.generate("System prompt", "User prompt")


def test_generate_strips_whitespace(client):
    data = valid_generation()
    data["message"]["content"] = '  {"status": "OK"}\n'

    with patch.object(
        client,
        "_request",
        side_effect=[installed_models(), data],
    ):
        result = client.generate(
            "System prompt",
            "User prompt",
        )

    assert result == '{"status": "OK"}'


def test_generate_connection_error(client):
    with (
        patch.object(
            client,
            "_request",
            side_effect=[
                installed_models(),
                OllamaConnectionError("offline"),
            ],
        ),
        pytest.raises(OllamaConnectionError),
    ):
        client.generate("System prompt", "User prompt")


@pytest.mark.parametrize(
    "schema",
    [
        ExplanationOutput,
        PracticalExamplesOutput,
        GlossaryOutput,
        ReviewOutput,
    ],
)
def test_generate_with_structured_output(client, schema):
    output_schema = schema.model_json_schema()

    with patch.object(
        client,
        "_request",
        side_effect=[
            installed_models(),
            valid_generation(),
        ],
    ) as mock_request:
        client.generate(
            system_prompt="System prompt",
            user_prompt="User prompt",
            output_schema=output_schema,
        )

    method, endpoint, payload = mock_request.call_args.args

    assert method == "POST"
    assert endpoint == "/api/chat"
    assert payload["format"] == output_schema
    assert payload["stream"] is False
    assert payload["think"] is False


def test_generate_without_output_schema(client):
    with patch.object(
        client,
        "_request",
        side_effect=[
            installed_models(),
            valid_generation(),
        ],
    ) as mock_request:
        client.generate(
            system_prompt="System prompt",
            user_prompt="User prompt",
        )

    payload = mock_request.call_args.args[2]

    assert payload["format"] == "json"
