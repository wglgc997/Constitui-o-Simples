"""Contratos de saida para conteudo gerado por IA."""

from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

NonEmptyString = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
    ),
]

ContentType = Literal[
    "explanation",
    "practical_examples",
    "glossary",
]

ReviewStatus = Literal[
    "passed",
    "needs_review",
    "failed",
]

IssueSeverity = Literal[
    "critical",
    "high",
    "medium",
    "low",
]


class AIOutputSchema(BaseModel):
    """Configuracao comum dos contratos de IA."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )


class GenerationOutput(AIOutputSchema):
    """Campos comuns aos conteudos gerados."""

    device_reference: NonEmptyString
    requires_review: bool
    review_notes: list[NonEmptyString]

    @model_validator(mode="after")
    def validate_review_consistency(self) -> Self:
        """Valida a consistencia das notas de revisao."""

        if self.requires_review != bool(self.review_notes):
            raise ValueError("Inconsistencia entre requires_review e review_notes.")

        return self


class ExplanationOutput(GenerationOutput):
    """Contrato de explicacao simplificada."""

    simplified_text: NonEmptyString


class PracticalExampleOutput(AIOutputSchema):
    """Contrato de um exemplo pratico."""

    title: NonEmptyString
    scenario: NonEmptyString
    constitutional_relation: NonEmptyString


class PracticalExamplesOutput(GenerationOutput):
    """Contrato de exemplos praticos."""

    examples: list[PracticalExampleOutput] = Field(
        max_length=2,
    )

    @model_validator(mode="after")
    def validate_examples(self) -> Self:
        """Exige revisao quando nenhum exemplo for gerado."""

        if not self.examples and not self.requires_review:
            raise ValueError("Ausencia de exemplos exige revisao.")

        return self


class GlossaryTermOutput(AIOutputSchema):
    """Contrato de um termo do glossario."""

    term: NonEmptyString
    definition: NonEmptyString


class GlossaryOutput(GenerationOutput):
    """Contrato de termos do glossario."""

    terms: list[GlossaryTermOutput] = Field(
        max_length=5,
    )

    @model_validator(mode="after")
    def validate_unique_terms(self) -> Self:
        """Impede termos duplicados."""

        normalized_terms = [item.term.casefold() for item in self.terms]

        if len(normalized_terms) != len(set(normalized_terms)):
            raise ValueError("O glossario possui termos duplicados.")

        return self


class ReviewIssueOutput(AIOutputSchema):
    """Contrato de uma irregularidade identificada."""

    criterion: NonEmptyString
    severity: IssueSeverity
    excerpt: str
    description: NonEmptyString
    recommendation: NonEmptyString


class ReviewOutput(AIOutputSchema):
    """Contrato de auditoria do conteudo gerado."""

    device_reference: NonEmptyString
    content_type: ContentType
    status: ReviewStatus
    issues: list[ReviewIssueOutput]
    review_notes: list[NonEmptyString]
    summary: NonEmptyString

    @model_validator(mode="after")
    def validate_review_status(self) -> Self:
        """Valida o status conforme a severidade dos problemas."""

        has_severe_issues = any(
            issue.severity in {"critical", "high"} for issue in self.issues
        )

        if has_severe_issues:
            if self.status != "failed":
                raise ValueError("Problemas graves exigem status failed.")

        elif self.issues:
            if self.status != "needs_review":
                raise ValueError("Problemas moderados ou leves exigem needs_review.")

        elif self.status == "failed":
            raise ValueError("Status failed exige problemas graves.")

        elif self.status == "needs_review" and not self.review_notes:
            raise ValueError("Status needs_review sem problemas exige notas.")

        return self
