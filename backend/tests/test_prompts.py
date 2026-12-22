"""Testes unitarios dos prompts constitucionais."""

import json
from copy import deepcopy

import pytest

from app.prompts.base import BASE_SYSTEM_PROMPT, PROMPT_VERSION
from app.prompts.explanation import (
    EXPLANATION_INSTRUCTIONS,
    build_explanation_prompt,
)
from app.prompts.glossary import (
    GLOSSARY_PROMPT,
    build_glossary_prompt,
)
from app.prompts.practical_examples import (
    PRACTICAL_EXAMPLE_INSTRUCTIONS,
    build_practical_examples_prompt,
)
from app.prompts.review import (
    REVIEW_INSTRUCIONS,
    build_review_prompt,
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

SOURCE_MARKER = "DADOS DA FONTE CONSTITUCIONAL:\n"
REVIEW_MARKER = "DADOS PARA AUDITORIA:\n"

GENERATION_BUILDERS = [
    build_explanation_prompt,
    build_practical_examples_prompt,
    build_glossary_prompt,
]


@pytest.fixture
def generated_content():
    """Retorna conteudo candidato para auditoria."""
    return {
        "device_reference": REFERENCE,
        "simplified_text": ("Todas as pessoas têm direito à saúde."),
        "requires_review": False,
        "review_notes": [],
    }


# ==========================================================
# PROMPT BASE
# ==========================================================


def test_prompt_version():
    assert PROMPT_VERSION == "1.0.0"


def test_base_prompt_is_not_empty():
    assert BASE_SYSTEM_PROMPT.strip()


@pytest.mark.parametrize(
    "section",
    [
        "IDENTIDADE",
        "OBJETIVO",
        "REGRAS JURÍDICAS",
        "REGRAS EDUCACIONAIS",
        "REGRAS DE SAÍDA",
    ],
)
def test_base_prompt_contains_required_sections(section):
    assert section in BASE_SYSTEM_PROMPT


# ==========================================================
# PROMPTS DE GERACAO
# ==========================================================


@pytest.mark.parametrize("builder", GENERATION_BUILDERS)
def test_generation_prompt_structure(builder):
    result = builder(REFERENCE, ORIGINAL_TEXT)

    assert isinstance(result, tuple)
    assert len(result) == 2

    system_prompt, user_prompt = result

    assert isinstance(system_prompt, str)
    assert isinstance(user_prompt, str)
    assert system_prompt.strip()
    assert user_prompt.strip()


@pytest.mark.parametrize("builder", GENERATION_BUILDERS)
def test_generation_prompt_includes_base_rules(builder):
    system_prompt, _ = builder(REFERENCE, ORIGINAL_TEXT)

    assert BASE_SYSTEM_PROMPT in system_prompt


@pytest.mark.parametrize(
    ("builder", "instructions"),
    [
        (
            build_explanation_prompt,
            EXPLANATION_INSTRUCTIONS,
        ),
        (build_practical_examples_prompt, PRACTICAL_EXAMPLE_INSTRUCTIONS),
        (
            build_glossary_prompt,
            GLOSSARY_PROMPT,
        ),
    ],
)
def test_generation_prompt_includes_specific_rules(
    builder,
    instructions,
):
    system_prompt, _ = builder(REFERENCE, ORIGINAL_TEXT)

    assert instructions in system_prompt


@pytest.mark.parametrize("builder", GENERATION_BUILDERS)
def test_generation_prompt_preserves_source(builder):
    _, user_prompt = builder(REFERENCE, ORIGINAL_TEXT)

    source_data = json.loads(user_prompt.split(SOURCE_MARKER, 1)[1])

    assert source_data == {
        "device_reference": REFERENCE,
        "original_text": ORIGINAL_TEXT,
    }


@pytest.mark.parametrize("builder", GENERATION_BUILDERS)
def test_generation_prompt_preserves_special_characters(builder):
    reference = "Art. 5º, § 1º"
    original_text = (
        'Texto com "aspas", acentuação, § e º.\nSegunda linha com uma barra: \\'
    )

    _, user_prompt = builder(reference, original_text)

    source_data = json.loads(user_prompt.split(SOURCE_MARKER, 1)[1])

    assert source_data["device_reference"] == reference
    assert source_data["original_text"] == original_text


@pytest.mark.parametrize("builder", GENERATION_BUILDERS)
@pytest.mark.parametrize("reference", ["", " ", "\n", "\t"])
def test_generation_prompt_rejects_empty_reference(
    builder,
    reference,
):
    with pytest.raises(
        ValueError,
        match="Referencia do dispositivo obrigatoria",
    ):
        builder(reference, ORIGINAL_TEXT)


@pytest.mark.parametrize("builder", GENERATION_BUILDERS)
@pytest.mark.parametrize("original_text", ["", " ", "\n", "\t"])
def test_generation_prompt_rejects_empty_original_text(
    builder,
    original_text,
):
    with pytest.raises(
        ValueError,
        match="Texto constitucional obrigatorio",
    ):
        builder(REFERENCE, original_text)


@pytest.mark.parametrize("builder", GENERATION_BUILDERS)
def test_generation_prompt_contains_common_output_fields(builder):
    system_prompt, _ = builder(REFERENCE, ORIGINAL_TEXT)

    for field in (
        "device_reference",
        "requires_review",
        "review_notes",
    ):
        assert f'"{field}"' in system_prompt


# ==========================================================
# SIMPLIFICACAO
# ==========================================================


def test_explanation_prompt_output_fields():
    system_prompt, _ = build_explanation_prompt(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    assert '"simplified_text"' in system_prompt


# ==========================================================
# EXEMPLOS PRATICOS
# ==========================================================


def test_practical_examples_prompt_output_fields():
    system_prompt, _ = build_practical_examples_prompt(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    for field in (
        "examples",
        "title",
        "scenario",
        "constitutional_relation",
    ):
        assert f'"{field}"' in system_prompt


# ==========================================================
# GLOSSARIO
# ==========================================================


def test_glossary_prompt_output_fields():
    system_prompt, _ = build_glossary_prompt(
        REFERENCE,
        ORIGINAL_TEXT,
    )

    for field in (
        "terms",
        "term",
        "definition",
    ):
        assert f'"{field}"' in system_prompt


# ==========================================================
# REVISAO
# ==========================================================


def test_review_prompt_structure(generated_content):
    result = build_review_prompt(
        REFERENCE,
        ORIGINAL_TEXT,
        "explanation",
        generated_content,
    )

    assert isinstance(result, tuple)
    assert len(result) == 2

    system_prompt, user_prompt = result

    assert isinstance(system_prompt, str)
    assert isinstance(user_prompt, str)
    assert system_prompt.strip()
    assert user_prompt.strip()


def test_review_prompt_includes_rules(generated_content):
    system_prompt, _ = build_review_prompt(
        REFERENCE,
        ORIGINAL_TEXT,
        "explanation",
        generated_content,
    )

    assert BASE_SYSTEM_PROMPT in system_prompt
    assert REVIEW_INSTRUCIONS in system_prompt


@pytest.mark.parametrize(
    ("content_type", "content_fields"),
    [
        (
            "explanation",
            {"simplified_text": "A saúde é direito de todos."},
        ),
        (
            "practical_examples",
            {
                "examples": [
                    {
                        "title": "Prevenção",
                        "scenario": "Uma campanha de vacinação.",
                        "constitutional_relation": ("Redução do risco de doenças."),
                    }
                ]
            },
        ),
        (
            "glossary",
            {
                "terms": [
                    {
                        "term": "agravos",
                        "definition": "Danos à saúde.",
                    }
                ]
            },
        ),
    ],
)
def test_review_prompt_supported_content_types(
    content_type,
    content_fields,
):
    content = {
        "device_reference": REFERENCE,
        "requires_review": False,
        "review_notes": [],
        **content_fields,
    }

    _, user_prompt = build_review_prompt(
        REFERENCE,
        ORIGINAL_TEXT,
        content_type,
        content,
    )

    source_data = json.loads(user_prompt.split(REVIEW_MARKER, 1)[1])

    assert source_data == {
        "device_reference": REFERENCE,
        "original_text": ORIGINAL_TEXT,
        "content_type": content_type,
        "generated_content": content,
    }


@pytest.mark.parametrize("reference", ["", " ", "\n", "\t"])
def test_review_prompt_rejects_empty_reference(
    reference,
    generated_content,
):
    with pytest.raises(
        ValueError,
        match="Referencia do dispositivo obrigatoria",
    ):
        build_review_prompt(
            reference,
            ORIGINAL_TEXT,
            "explanation",
            generated_content,
        )


@pytest.mark.parametrize("original_text", ["", " ", "\n", "\t"])
def test_review_prompt_rejects_empty_original_text(
    original_text,
    generated_content,
):
    with pytest.raises(
        ValueError,
        match="Texto constitucional obrigatorio",
    ):
        build_review_prompt(
            REFERENCE,
            original_text,
            "explanation",
            generated_content,
        )


@pytest.mark.parametrize(
    "content_type",
    ["", "unknown", "article", "summary", None],
)
def test_review_prompt_rejects_invalid_content_type(
    content_type,
    generated_content,
):
    with pytest.raises(
        ValueError,
        match="Tipo de conteúdo invalido",
    ):
        build_review_prompt(
            REFERENCE,
            ORIGINAL_TEXT,
            content_type,
            generated_content,
        )


@pytest.mark.parametrize(
    "content",
    [{}, [], "", None, 123, True],
)
def test_review_prompt_rejects_invalid_content(content):
    with pytest.raises(
        ValueError,
        match="Conteudo gerado obrigatorio",
    ):
        build_review_prompt(
            REFERENCE,
            ORIGINAL_TEXT,
            "explanation",
            content,
        )


def test_review_prompt_preserves_generated_content(
    generated_content,
):
    original_content = deepcopy(generated_content)

    _, user_prompt = build_review_prompt(
        REFERENCE,
        ORIGINAL_TEXT,
        "explanation",
        generated_content,
    )

    source_data = json.loads(user_prompt.split(REVIEW_MARKER, 1)[1])

    assert source_data["generated_content"] == original_content
    assert generated_content == original_content


def test_review_prompt_output_fields(generated_content):
    system_prompt, _ = build_review_prompt(
        REFERENCE,
        ORIGINAL_TEXT,
        "explanation",
        generated_content,
    )

    for field in (
        "device_reference",
        "content_type",
        "status",
        "issues",
        "criterion",
        "severity",
        "excerpt",
        "description",
        "recommendation",
        "review_notes",
        "summary",
    ):
        assert f'"{field}"' in system_prompt


@pytest.mark.parametrize(
    "status",
    ["passed", "needs_review", "failed"],
)
def test_review_prompt_contains_supported_status(
    status,
    generated_content,
):
    system_prompt, _ = build_review_prompt(
        REFERENCE,
        ORIGINAL_TEXT,
        "explanation",
        generated_content,
    )

    assert f"{status}:" in system_prompt


@pytest.mark.parametrize(
    "severity",
    ["critical", "high", "medium", "low"],
)
def test_review_prompt_contains_supported_severity(
    severity,
    generated_content,
):
    system_prompt, _ = build_review_prompt(
        REFERENCE,
        ORIGINAL_TEXT,
        "explanation",
        generated_content,
    )

    assert f"{severity}:" in system_prompt
