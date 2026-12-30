"""Testes unitarios do servico de geracao constitucional."""

import json
from unittest.mock import Mock, patch

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.ai_content import (
    ExplanationOutput,
    GlossaryOutput,
    PracticalExamplesOutput,
    ReviewOutput,
)
from app.services.generation_service import (
    GenerationDisabledError,
    GenerationError,
    GenerationService,
    GenerationValidationError,
)
from app.services.ollama_client import (
    OllamaClient,
    OllamaConfigurationError,
    OllamaConnectionError,
    OllamaResponseError,
)

REFERENCE = "Art. 196"

ORIGINAL_TEXT = (
    "A saúde é direito de todos e dever do Estado, "
    "garantido mediante políticas sociais e econômicas "
    "que visem à redução do risco de doença e de outros "
    "agravos e ao acesso universal e igualitário às "
    "ações e serviços para sua promoção, proteção "
    "e recuperação."
)


@pytest.fixture
def config():
    return Settings(
        _env_file=None,
        DATABASE_URL="postgresql://test:test@localhost/test",
        AI_GENERATION_ENABLED=True,
        AI_REVIEW_ENABLED=True,
        AUTO_PUBLISH_AI_CONTENT=False,
    )


@pytest.fixture
def client():
    return Mock(spec=OllamaClient)


@pytest.fixture
def service(config, client):
    return GenerationService(
        config=config,
        client=client,
    )


@pytest.fixture
def explanation():
    return {
        "device_reference": REFERENCE,
        "simplified_text": "A saúde é um direito de todos.",
        "requires_review": False,
        "review_notes": [],
    }


@pytest.fixture
def examples():
    return {
        "device_reference": REFERENCE,
        "requires_review": False,
        "review_notes": [],
        "examples": [
            {
                "title": "Acesso à saúde",
                "scenario": "Uma pessoa procura atendimento.",
                "constitutional_relation": "Direito à saúde.",
            }
        ],
    }


@pytest.fixture
def glossary():
    return {
        "device_reference": REFERENCE,
        "requires_review": False,
        "review_notes": [],
        "terms": [
            {
                "term": "universal",
                "definition": "Destinado a todos.",
            }
        ],
    }


@pytest.fixture
def review():
    return {
        "device_reference": REFERENCE,
        "content_type": "explanation",
        "status": "passed",
        "issues": [],
        "review_notes": [],
        "summary": "Nenhum problema identificado.",
    }


# Inicializacao e excecoes


def test_service_initialization(service, config, client):
    assert service._config is config
    assert service._client is client


def test_service_default_client(config):
    with patch("app.services.generation_service.OllamaClient") as mock_client:
        service = GenerationService(config=config)

    mock_client.assert_called_once_with(config)

    assert service._client is mock_client.return_value


@pytest.mark.parametrize(
    "exception",
    [
        GenerationDisabledError,
        GenerationValidationError,
    ],
)
def test_exception_hierarchy(exception):
    assert issubclass(exception, GenerationError)


# Feature flags


@pytest.mark.parametrize(
    "method",
    [
        "generate_explanation",
        "generate_practical_examples",
        "generate_glossary",
    ],
)
def test_generation_disabled(
    service,
    config,
    client,
    method,
):
    config.AI_GENERATION_ENABLED = False

    with pytest.raises(
        GenerationDisabledError,
        match="geracao de conteudo",
    ):
        getattr(service, method)(
            REFERENCE,
            ORIGINAL_TEXT,
        )

    client.generate.assert_not_called()


def test_review_disabled(
    service,
    config,
    client,
    explanation,
):
    config.AI_REVIEW_ENABLED = False

    with pytest.raises(
        GenerationDisabledError,
        match="auditoria",
    ):
        service.review_content(
            REFERENCE,
            ORIGINAL_TEXT,
            "explanation",
            explanation,
        )

    client.generate.assert_not_called()


def test_generation_independent_of_review(
    service,
    config,
    client,
    explanation,
):
    config.AI_REVIEW_ENABLED = False

    client.generate.return_value = json.dumps(explanation)

    result = service.generate_explanation(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    assert isinstance(result, ExplanationOutput)


def test_review_independent_of_generation(
    service,
    config,
    client,
    explanation,
    review,
):
    config.AI_GENERATION_ENABLED = False

    client.generate.return_value = json.dumps(review)

    result = service.review_content(
        REFERENCE,
        ORIGINAL_TEXT,
        "explanation",
        explanation,
    )

    assert isinstance(result, ReviewOutput)


# Explicacao simplificada


def test_generate_explanation(
    service,
    client,
    explanation,
):
    client.generate.return_value = json.dumps(explanation)

    result = service.generate_explanation(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    assert isinstance(result, ExplanationOutput)
    assert result.model_dump() == explanation

    client.generate.assert_called_once()

    payload = client.generate.call_args.kwargs

    assert payload["output_schema"] == (ExplanationOutput.model_json_schema())

    assert REFERENCE in payload["user_prompt"]
    assert ORIGINAL_TEXT in payload["user_prompt"]
    assert payload["system_prompt"].strip()


def test_explanation_requires_review(
    service,
    client,
    explanation,
):
    explanation["requires_review"] = True
    explanation["review_notes"] = ["Revisar fidelidade constitucional."]

    client.generate.return_value = json.dumps(explanation)

    result = service.generate_explanation(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    assert result.requires_review is True
    assert len(result.review_notes) == 1


# Exemplos praticos


def test_generate_practical_examples(
    service,
    client,
    examples,
):
    client.generate.return_value = json.dumps(examples)

    result = service.generate_practical_examples(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    assert isinstance(result, PracticalExamplesOutput)
    assert result.model_dump() == examples

    client.generate.assert_called_once()

    payload = client.generate.call_args.kwargs

    assert payload["output_schema"] == (PracticalExamplesOutput.model_json_schema())

    assert ORIGINAL_TEXT in payload["user_prompt"]


def test_empty_examples_requires_review(
    service,
    client,
    examples,
):
    examples["examples"] = []
    examples["requires_review"] = True
    examples["review_notes"] = ["Nao foi possivel gerar exemplos seguros."]

    client.generate.return_value = json.dumps(examples)

    result = service.generate_practical_examples(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    assert result.examples == []
    assert result.requires_review is True


# Glossario


def test_generate_glossary(
    service,
    client,
    glossary,
):
    client.generate.return_value = json.dumps(glossary)

    result = service.generate_glossary(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    assert isinstance(result, GlossaryOutput)
    assert result.model_dump() == glossary

    client.generate.assert_called_once()

    payload = client.generate.call_args.kwargs

    assert payload["output_schema"] == (GlossaryOutput.model_json_schema())

    assert ORIGINAL_TEXT in payload["user_prompt"]


@pytest.mark.parametrize(
    "term",
    [
        "universal",
        "UNIVERSAL",
        "Universal",
        " universal ",
        "políticas sociais",
        "POLÍTICAS SOCIAIS",
        "políticas   sociais",
        "políticas\nsociais",
    ],
)
def test_glossary_normalization(
    service,
    client,
    glossary,
    term,
):
    glossary["terms"][0]["term"] = term

    client.generate.return_value = json.dumps(glossary)

    result = service.generate_glossary(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    assert len(result.terms) == 1


@pytest.mark.parametrize(
    "term",
    [
        "hospital",
        "medicamento",
        "univers",
        "igual",
        "social",
        "universal igualitário",
        "politicas sociais",
    ],
)
def test_glossary_term_not_in_source(
    service,
    client,
    glossary,
    term,
):
    glossary["terms"][0]["term"] = term

    client.generate.return_value = json.dumps(glossary)

    with pytest.raises(
        GenerationValidationError,
        match="Termo ausente",
    ):
        service.generate_glossary(
            REFERENCE,
            ORIGINAL_TEXT,
        )


def test_empty_glossary(
    service,
    client,
    glossary,
):
    glossary["terms"] = []

    client.generate.return_value = json.dumps(glossary)

    result = service.generate_glossary(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    assert result.terms == []


def test_multiple_glossary_terms(
    service,
    client,
    glossary,
):
    glossary["terms"].append(
        {
            "term": "igualitário",
            "definition": "Que busca igualdade.",
        }
    )

    client.generate.return_value = json.dumps(glossary)

    result = service.generate_glossary(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    assert len(result.terms) == 2


def test_glossary_rejects_invalid_second_term(
    service,
    client,
    glossary,
):
    glossary["terms"].append(
        {
            "term": "hospital",
            "definition": "Unidade de atendimento.",
        }
    )

    client.generate.return_value = json.dumps(glossary)

    with pytest.raises(GenerationValidationError):
        service.generate_glossary(
            REFERENCE,
            ORIGINAL_TEXT,
        )


# Auditoria


@pytest.mark.parametrize(
    ("content_type", "fixture_name"),
    [
        ("explanation", "explanation"),
        ("practical_examples", "examples"),
        ("glossary", "glossary"),
    ],
)
def test_review_content(
    service,
    client,
    review,
    content_type,
    fixture_name,
    request,
):
    generated_content = request.getfixturevalue(fixture_name)

    review["content_type"] = content_type

    client.generate.return_value = json.dumps(review)

    result = service.review_content(
        REFERENCE,
        ORIGINAL_TEXT,
        content_type,
        generated_content,
    )

    assert isinstance(result, ReviewOutput)
    assert result.model_dump() == review

    client.generate.assert_called_once()

    payload = client.generate.call_args.kwargs

    assert payload["output_schema"] == (ReviewOutput.model_json_schema())

    assert ORIGINAL_TEXT in payload["user_prompt"]
    assert content_type in payload["user_prompt"]


def test_review_content_type_mismatch(
    service,
    client,
    explanation,
    review,
):
    review["content_type"] = "glossary"

    client.generate.return_value = json.dumps(review)

    with pytest.raises(
        GenerationValidationError,
        match="Tipo de conteudo auditado divergente",
    ):
        service.review_content(
            REFERENCE,
            ORIGINAL_TEXT,
            "explanation",
            explanation,
        )


def test_review_failed_status(
    service,
    client,
    explanation,
    review,
):
    review["status"] = "failed"

    review["issues"] = [
        {
            "criterion": "Fidelidade constitucional",
            "severity": "high",
            "excerpt": "",
            "description": "Omissao relevante.",
            "recommendation": "Revisar a explicacao.",
        }
    ]

    client.generate.return_value = json.dumps(review)

    result = service.review_content(
        REFERENCE,
        ORIGINAL_TEXT,
        "explanation",
        explanation,
    )

    assert result.status == "failed"
    assert len(result.issues) == 1


def test_review_needs_review_status(
    service,
    client,
    explanation,
    review,
):
    review["status"] = "needs_review"
    review["review_notes"] = ["Existe incerteza relevante."]

    client.generate.return_value = json.dumps(review)

    result = service.review_content(
        REFERENCE,
        ORIGINAL_TEXT,
        "explanation",
        explanation,
    )

    assert result.status == "needs_review"


# Validacao da referencia constitucional


@pytest.mark.parametrize(
    ("method", "fixture_name"),
    [
        ("generate_explanation", "explanation"),
        ("generate_practical_examples", "examples"),
        ("generate_glossary", "glossary"),
    ],
)
def test_reference_mismatch(
    service,
    client,
    method,
    fixture_name,
    request,
):
    data = request.getfixturevalue(fixture_name)
    data["device_reference"] = "Art. 197"

    client.generate.return_value = json.dumps(data)

    with pytest.raises(
        GenerationValidationError,
        match="Referencia constitucional divergente",
    ):
        getattr(service, method)(
            REFERENCE,
            ORIGINAL_TEXT,
        )


def test_review_reference_mismatch(
    service,
    client,
    explanation,
    review,
):
    review["device_reference"] = "Art. 197"

    client.generate.return_value = json.dumps(review)

    with pytest.raises(
        GenerationValidationError,
        match="Referencia constitucional divergente",
    ):
        service.review_content(
            REFERENCE,
            ORIGINAL_TEXT,
            "explanation",
            explanation,
        )


def test_reference_whitespace(
    service,
    client,
    explanation,
):
    client.generate.return_value = json.dumps(explanation)

    result = service.generate_explanation(
        "  Art. 196  ",
        ORIGINAL_TEXT,
    )

    assert result.device_reference == REFERENCE


# Respostas invalidas


@pytest.mark.parametrize(
    "response",
    [
        "",
        "invalid json",
        "{}",
        "[]",
        "null",
        '{"device_reference": "Art. 196"}',
    ],
)
def test_invalid_generated_response(
    service,
    client,
    response,
):
    client.generate.return_value = response

    with pytest.raises(
        GenerationValidationError,
        match="Resposta invalida para ExplanationOutput",
    ) as exc_info:
        service.generate_explanation(
            REFERENCE,
            ORIGINAL_TEXT,
        )

    assert isinstance(
        exc_info.value.__cause__,
        ValidationError,
    )


@pytest.mark.parametrize(
    ("method", "fixture_name"),
    [
        ("generate_explanation", "explanation"),
        ("generate_practical_examples", "examples"),
        ("generate_glossary", "glossary"),
    ],
)
def test_invalid_review_consistency(
    service,
    client,
    method,
    fixture_name,
    request,
):
    data = request.getfixturevalue(fixture_name)

    data["requires_review"] = True
    data["review_notes"] = []

    client.generate.return_value = json.dumps(data)

    with pytest.raises(GenerationValidationError):
        getattr(service, method)(
            REFERENCE,
            ORIGINAL_TEXT,
        )


def test_invalid_review_response(
    service,
    client,
    explanation,
    review,
):
    review["status"] = "failed"
    review["issues"] = []

    client.generate.return_value = json.dumps(review)

    with pytest.raises(
        GenerationValidationError,
        match="Resposta invalida para ReviewOutput",
    ):
        service.review_content(
            REFERENCE,
            ORIGINAL_TEXT,
            "explanation",
            explanation,
        )


# Propagacao de erros do Ollama


@pytest.mark.parametrize(
    "exception",
    [
        OllamaConnectionError,
        OllamaConfigurationError,
        OllamaResponseError,
    ],
)
def test_ollama_error_propagation(
    service,
    client,
    exception,
):
    client.generate.side_effect = exception("Falha simulada.")

    with pytest.raises(
        exception,
        match="Falha simulada",
    ):
        service.generate_explanation(
            REFERENCE,
            ORIGINAL_TEXT,
        )


# Validacao dos dados de entrada


@pytest.mark.parametrize(
    "method",
    [
        "generate_explanation",
        "generate_practical_examples",
        "generate_glossary",
    ],
)
@pytest.mark.parametrize(
    ("reference", "original_text"),
    [
        ("", ORIGINAL_TEXT),
        (" ", ORIGINAL_TEXT),
        (REFERENCE, ""),
        (REFERENCE, " "),
    ],
)
def test_invalid_source(
    service,
    client,
    method,
    reference,
    original_text,
):
    with pytest.raises(ValueError):
        getattr(service, method)(
            reference,
            original_text,
        )

    client.generate.assert_not_called()


@pytest.mark.parametrize(
    ("reference", "original_text", "content_type", "content"),
    [
        ("", ORIGINAL_TEXT, "explanation", {"test": True}),
        (REFERENCE, "", "explanation", {"test": True}),
        (REFERENCE, ORIGINAL_TEXT, "unknown", {"test": True}),
        (REFERENCE, ORIGINAL_TEXT, "explanation", {}),
    ],
)
def test_invalid_review_input(
    service,
    client,
    reference,
    original_text,
    content_type,
    content,
):
    with pytest.raises(ValueError):
        service.review_content(
            reference,
            original_text,
            content_type,
            content,
        )

    client.generate.assert_not_called()
