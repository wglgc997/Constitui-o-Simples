"""Testes dos contratos de saida de conteudo gerado por IA."""

import pytest
from pydantic import ValidationError

from app.schemas.ai_content import (
    ExplanationOutput,
    GlossaryOutput,
    PracticalExamplesOutput,
    ReviewOutput,
)


@pytest.fixture
def explanation():
    return {
        "device_reference": "Art. 196",
        "simplified_text": "A saude e um direito de todos.",
        "requires_review": False,
        "review_notes": [],
    }


@pytest.fixture
def examples():
    return {
        "device_reference": "Art. 196",
        "requires_review": False,
        "review_notes": [],
        "examples": [
            {
                "title": "Acesso a saude",
                "scenario": "Uma pessoa procura atendimento.",
                "constitutional_relation": "Direito a saude.",
            }
        ],
    }


@pytest.fixture
def glossary():
    return {
        "device_reference": "Art. 196",
        "requires_review": False,
        "review_notes": [],
        "terms": [
            {
                "term": "Universal",
                "definition": "Destinado a todos.",
            }
        ],
    }


@pytest.fixture
def review():
    return {
        "device_reference": "Art. 196",
        "content_type": "explanation",
        "status": "passed",
        "issues": [],
        "review_notes": [],
        "summary": "Nenhum problema identificado.",
    }


def make_issue(severity):
    return {
        "criterion": "Fidelidade constitucional",
        "severity": severity,
        "excerpt": "",
        "description": "Problema identificado.",
        "recommendation": "Revisar o conteudo.",
    }


# Contratos gerais


@pytest.mark.parametrize(
    "schema",
    [
        ExplanationOutput,
        PracticalExamplesOutput,
        GlossaryOutput,
        ReviewOutput,
    ],
)
def test_json_schema(schema):
    result = schema.model_json_schema()

    assert result["type"] == "object"
    assert result["additionalProperties"] is False
    assert result["required"]


@pytest.mark.parametrize(
    ("schema", "fixture_name"),
    [
        (ExplanationOutput, "explanation"),
        (PracticalExamplesOutput, "examples"),
        (GlossaryOutput, "glossary"),
        (ReviewOutput, "review"),
    ],
)
def test_valid_contract(schema, fixture_name, request):
    data = request.getfixturevalue(fixture_name)

    result = schema.model_validate(data)

    assert result.model_dump() == data


@pytest.mark.parametrize(
    ("schema", "fixture_name"),
    [
        (ExplanationOutput, "explanation"),
        (PracticalExamplesOutput, "examples"),
        (GlossaryOutput, "glossary"),
        (ReviewOutput, "review"),
    ],
)
def test_extra_fields(schema, fixture_name, request):
    data = request.getfixturevalue(fixture_name)
    data["unexpected_field"] = "invalid"

    with pytest.raises(ValidationError):
        schema.model_validate(data)


@pytest.mark.parametrize(
    ("schema", "fixture_name"),
    [
        (ExplanationOutput, "explanation"),
        (PracticalExamplesOutput, "examples"),
        (GlossaryOutput, "glossary"),
        (ReviewOutput, "review"),
    ],
)
def test_missing_required_fields(schema, fixture_name, request):
    data = request.getfixturevalue(fixture_name)

    for field in data:
        incomplete = data.copy()
        incomplete.pop(field)

        with pytest.raises(ValidationError):
            schema.model_validate(incomplete)


# Explicacao simplificada


@pytest.mark.parametrize(
    "value",
    ["", " ", "\n", "\t", None, 123, [], {}],
)
def test_invalid_simplified_text(explanation, value):
    explanation["simplified_text"] = value

    with pytest.raises(ValidationError):
        ExplanationOutput.model_validate(explanation)


@pytest.mark.parametrize(
    "value",
    ["", " ", None, 196],
)
def test_invalid_device_reference(explanation, value):
    explanation["device_reference"] = value

    with pytest.raises(ValidationError):
        ExplanationOutput.model_validate(explanation)


@pytest.mark.parametrize(
    "value",
    ["true", "false", 1, 0, None],
)
def test_strict_boolean(explanation, value):
    explanation["requires_review"] = value

    with pytest.raises(ValidationError):
        ExplanationOutput.model_validate(explanation)


def test_strip_whitespace(explanation):
    explanation["simplified_text"] = "  Texto valido.  "

    result = ExplanationOutput.model_validate(explanation)

    assert result.simplified_text == "Texto valido."


def test_explanation_json_roundtrip(explanation):
    result = ExplanationOutput.model_validate(explanation)

    restored = ExplanationOutput.model_validate_json(result.model_dump_json())

    assert restored == result


# Consistencia da revisao


@pytest.mark.parametrize(
    ("requires_review", "notes"),
    [
        (True, []),
        (False, ["Revisao necessaria."]),
    ],
)
def test_inconsistent_review(
    explanation,
    requires_review,
    notes,
):
    explanation["requires_review"] = requires_review
    explanation["review_notes"] = notes

    with pytest.raises(ValidationError, match="Inconsistencia"):
        ExplanationOutput.model_validate(explanation)


def test_valid_review_notes(explanation):
    explanation["requires_review"] = True
    explanation["review_notes"] = ["Revisar explicacao."]

    result = ExplanationOutput.model_validate(explanation)

    assert result.requires_review is True
    assert len(result.review_notes) == 1


@pytest.mark.parametrize(
    "notes",
    [[""], [" "], [123], [None], "invalid", None],
)
def test_invalid_review_notes(explanation, notes):
    explanation["requires_review"] = True
    explanation["review_notes"] = notes

    with pytest.raises(ValidationError):
        ExplanationOutput.model_validate(explanation)


# Exemplos praticos


def test_two_examples_allowed(examples):
    examples["examples"] *= 2

    result = PracticalExamplesOutput.model_validate(examples)

    assert len(result.examples) == 2


def test_examples_limit(examples):
    examples["examples"] *= 3

    with pytest.raises(ValidationError):
        PracticalExamplesOutput.model_validate(examples)


def test_empty_examples_without_review(examples):
    examples["examples"] = []

    with pytest.raises(ValidationError, match="Ausencia de exemplos"):
        PracticalExamplesOutput.model_validate(examples)


def test_empty_examples_with_review(examples):
    examples["examples"] = []
    examples["requires_review"] = True
    examples["review_notes"] = ["Nao foi possivel gerar exemplos."]

    result = PracticalExamplesOutput.model_validate(examples)

    assert result.examples == []
    assert result.requires_review is True


@pytest.mark.parametrize(
    "field",
    ["title", "scenario", "constitutional_relation"],
)
def test_empty_example_fields(examples, field):
    examples["examples"][0][field] = " "

    with pytest.raises(ValidationError):
        PracticalExamplesOutput.model_validate(examples)


def test_extra_example_field(examples):
    examples["examples"][0]["unexpected"] = "invalid"

    with pytest.raises(ValidationError):
        PracticalExamplesOutput.model_validate(examples)


# Glossario


def test_five_terms_allowed(glossary):
    glossary["terms"] = [
        {
            "term": f"Termo {index}",
            "definition": "Definicao.",
        }
        for index in range(5)
    ]

    result = GlossaryOutput.model_validate(glossary)

    assert len(result.terms) == 5


def test_glossary_limit(glossary):
    glossary["terms"] = [
        {
            "term": f"Termo {index}",
            "definition": "Definicao.",
        }
        for index in range(6)
    ]

    with pytest.raises(ValidationError):
        GlossaryOutput.model_validate(glossary)


def test_empty_glossary_allowed(glossary):
    glossary["terms"] = []

    result = GlossaryOutput.model_validate(glossary)

    assert result.terms == []


@pytest.mark.parametrize(
    "duplicate",
    ["Universal", "universal", "UNIVERSAL", " Universal "],
)
def test_duplicate_glossary_terms(glossary, duplicate):
    glossary["terms"].append(
        {
            "term": duplicate,
            "definition": "Outra definicao.",
        }
    )

    with pytest.raises(ValidationError, match="duplicados"):
        GlossaryOutput.model_validate(glossary)


@pytest.mark.parametrize("field", ["term", "definition"])
def test_empty_glossary_fields(glossary, field):
    glossary["terms"][0][field] = ""

    with pytest.raises(ValidationError):
        GlossaryOutput.model_validate(glossary)


def test_extra_glossary_field(glossary):
    glossary["terms"][0]["unexpected"] = "invalid"

    with pytest.raises(ValidationError):
        GlossaryOutput.model_validate(glossary)


# Auditoria


@pytest.mark.parametrize(
    "content_type",
    ["explanation", "practical_examples", "glossary"],
)
def test_valid_content_types(review, content_type):
    review["content_type"] = content_type

    result = ReviewOutput.model_validate(review)

    assert result.content_type == content_type


def test_invalid_content_type(review):
    review["content_type"] = "unknown"

    with pytest.raises(ValidationError):
        ReviewOutput.model_validate(review)


def test_invalid_review_status(review):
    review["status"] = "approved"

    with pytest.raises(ValidationError):
        ReviewOutput.model_validate(review)


def test_invalid_issue_severity(review):
    review["issues"] = [make_issue("unknown")]

    with pytest.raises(ValidationError):
        ReviewOutput.model_validate(review)


@pytest.mark.parametrize("severity", ["critical", "high"])
def test_severe_issues_failed(review, severity):
    review["status"] = "failed"
    review["issues"] = [make_issue(severity)]

    result = ReviewOutput.model_validate(review)

    assert result.status == "failed"


@pytest.mark.parametrize("severity", ["critical", "high"])
@pytest.mark.parametrize("status", ["passed", "needs_review"])
def test_severe_issues_invalid_status(review, severity, status):
    review["status"] = status
    review["issues"] = [make_issue(severity)]

    with pytest.raises(ValidationError, match="Problemas graves"):
        ReviewOutput.model_validate(review)


@pytest.mark.parametrize("severity", ["medium", "low"])
def test_minor_issues_needs_review(review, severity):
    review["status"] = "needs_review"
    review["issues"] = [make_issue(severity)]

    result = ReviewOutput.model_validate(review)

    assert result.status == "needs_review"


@pytest.mark.parametrize("severity", ["medium", "low"])
@pytest.mark.parametrize("status", ["passed", "failed"])
def test_minor_issues_invalid_status(review, severity, status):
    review["status"] = status
    review["issues"] = [make_issue(severity)]

    with pytest.raises(
        ValidationError,
        match="Problemas moderados ou leves",
    ):
        ReviewOutput.model_validate(review)


def test_mixed_severity(review):
    review["status"] = "failed"
    review["issues"] = [
        make_issue("low"),
        make_issue("high"),
    ]

    result = ReviewOutput.model_validate(review)

    assert result.status == "failed"


def test_failed_without_issues(review):
    review["status"] = "failed"

    with pytest.raises(ValidationError, match="exige problemas graves"):
        ReviewOutput.model_validate(review)


def test_needs_review_without_notes(review):
    review["status"] = "needs_review"

    with pytest.raises(ValidationError, match="exige notas"):
        ReviewOutput.model_validate(review)


def test_needs_review_with_notes(review):
    review["status"] = "needs_review"
    review["review_notes"] = ["Existe incerteza relevante."]

    result = ReviewOutput.model_validate(review)

    assert result.status == "needs_review"


def test_passed_with_scope_notes(review):
    review["review_notes"] = ["Auditoria limitada ao texto fornecido."]

    result = ReviewOutput.model_validate(review)

    assert result.status == "passed"


@pytest.mark.parametrize(
    "field",
    ["criterion", "description", "recommendation"],
)
def test_empty_issue_fields(review, field):
    review["status"] = "failed"
    issue = make_issue("high")
    issue[field] = ""
    review["issues"] = [issue]

    with pytest.raises(ValidationError):
        ReviewOutput.model_validate(review)


def test_empty_excerpt_allowed(review):
    review["status"] = "failed"
    review["issues"] = [make_issue("high")]

    result = ReviewOutput.model_validate(review)

    assert result.issues[0].excerpt == ""


def test_extra_issue_field(review):
    review["status"] = "failed"
    issue = make_issue("high")
    issue["unexpected"] = "invalid"
    review["issues"] = [issue]

    with pytest.raises(ValidationError):
        ReviewOutput.model_validate(review)
