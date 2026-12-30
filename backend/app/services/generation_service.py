"""Servico de geracao antecipada de conteudo constitucional."""

import re
from typing import TypeVar

from pydantic import ValidationError

from app.core.config import Settings, settings
from app.prompts.explanation import build_explanation_prompt
from app.prompts.glossary import build_glossary_prompt
from app.prompts.practical_examples import (
    build_practical_examples_prompt,
)
from app.prompts.review import build_review_prompt
from app.schemas.ai_content import (
    AIOutputSchema,
    ContentType,
    ExplanationOutput,
    GlossaryOutput,
    PracticalExamplesOutput,
    ReviewOutput,
)
from app.services.ollama_client import OllamaClient

OutputType = TypeVar(
    "OutputType",
    bound=AIOutputSchema,
)


class GenerationError(Exception):
    """Erro base do servico de geracao."""


class GenerationDisabledError(GenerationError):
    """Geracao ou auditoria desabilitada."""


class GenerationValidationError(GenerationError):
    """Conteudo gerado invalido."""


class GenerationService:
    """Orquestra a geracao de conteudo constitucional."""

    def __init__(
        self,
        config: Settings = settings,
        client: OllamaClient | None = None,
    ) -> None:
        self._config = config
        self._client = client if client is not None else OllamaClient(config)

    def _ensure_generation_enabled(self) -> None:
        """Verifica se a geracao esta habilitada."""

        if not self._config.AI_GENERATION_ENABLED:
            raise GenerationDisabledError(
                "A geracao de conteudo por IA esta desabilitada."
            )

    def _ensure_review_enabled(self) -> None:
        """Verifica se a auditoria esta habilitada."""

        if not self._config.AI_REVIEW_ENABLED:
            raise GenerationDisabledError("A auditoria por IA esta desabilitada.")

    def _generate(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[OutputType],
    ) -> OutputType:
        """Executa a inferencia e valida o contrato de saida."""

        raw_content = self._client.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            output_schema=schema.model_json_schema(),
        )

        try:
            return schema.model_validate_json(raw_content)

        except ValidationError as exc:
            raise GenerationValidationError(
                f"Resposta invalida para {schema.__name__}."
            ) from exc

    @staticmethod
    def _validate_reference(
        expected: str,
        received: str,
    ) -> None:
        """Garante a correspondencia da referencia constitucional."""

        if expected.strip() != received:
            raise GenerationValidationError("Referencia constitucional divergente.")

    @staticmethod
    def _normalize_text(value: str) -> str:
        """Normaliza caixa e espacos para comparacao textual."""

        return " ".join(value.casefold().split())

    def _validate_glossary_terms(
        self,
        original_text: str,
        result: GlossaryOutput,
    ) -> None:
        """Verifica se os termos estao presentes na fonte."""

        normalized_source = self._normalize_text(original_text)

        for item in result.terms:
            normalized_term = self._normalize_text(item.term)

            pattern = rf"(?<!\w){re.escape(normalized_term)}(?!\w)"

            if not re.search(pattern, normalized_source):
                raise GenerationValidationError(
                    f"Termo ausente no texto constitucional: {item.term}."
                )

    def generate_explanation(
        self,
        device_reference: str,
        original_text: str,
    ) -> ExplanationOutput:
        """Gera uma explicacao simplificada."""

        self._ensure_generation_enabled()

        system_prompt, user_prompt = build_explanation_prompt(
            device_reference,
            original_text,
        )

        result = self._generate(
            system_prompt,
            user_prompt,
            ExplanationOutput,
        )

        self._validate_reference(
            device_reference,
            result.device_reference,
        )

        return result

    def generate_practical_examples(
        self,
        device_reference: str,
        original_text: str,
    ) -> PracticalExamplesOutput:
        """Gera exemplos praticos."""

        self._ensure_generation_enabled()

        system_prompt, user_prompt = build_practical_examples_prompt(
            device_reference,
            original_text,
        )

        result = self._generate(
            system_prompt,
            user_prompt,
            PracticalExamplesOutput,
        )

        self._validate_reference(
            device_reference,
            result.device_reference,
        )

        return result

    def generate_glossary(
        self,
        device_reference: str,
        original_text: str,
    ) -> GlossaryOutput:
        """Gera termos do glossario constitucional."""

        self._ensure_generation_enabled()

        system_prompt, user_prompt = build_glossary_prompt(
            device_reference,
            original_text,
        )

        result = self._generate(
            system_prompt,
            user_prompt,
            GlossaryOutput,
        )

        self._validate_reference(
            device_reference,
            result.device_reference,
        )

        self._validate_glossary_terms(
            original_text,
            result,
        )

        return result

    def review_content(
        self,
        device_reference: str,
        original_text: str,
        content_type: ContentType,
        generated_content: dict,
    ) -> ReviewOutput:
        """Executa a auditoria do conteudo gerado."""

        self._ensure_review_enabled()

        system_prompt, user_prompt = build_review_prompt(
            device_reference,
            original_text,
            content_type,
            generated_content,
        )

        result = self._generate(
            system_prompt,
            user_prompt,
            ReviewOutput,
        )

        self._validate_reference(
            device_reference,
            result.device_reference,
        )

        if result.content_type != content_type:
            raise GenerationValidationError("Tipo de conteudo auditado divergente.")

        return result
