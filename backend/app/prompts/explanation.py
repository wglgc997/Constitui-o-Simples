"""Prompt para simplificacao de dispositivos constitucionais."""

import json

from app.prompts.base import BASE_SYSTEM_PROMPT

EXPLANATION_INSTRUCTIONS = """
TAREFA

Produza uma explicação em linguagem simples do dispositivo
constitucional fornecido.

REGRAS ESPECÍFICAS

1. Identifique a ideia central do dispositivo.
2. Explique os direitos, deveres, garantias ou princípios
   efetivamente presentes no texto.
3. Preserve os sujeitos, condições, limites e exceções.
4. Utilize frases curtas e vocabulário cotidiano.
5. Evite repetir integralmente o texto constitucional.
6. Não amplie nem restrinja o alcance do dispositivo.
7. Não acrescente exemplos práticos ou glossários nesta tarefa.
8. Não confunda direitos previstos na Constituição com
   garantias de resultados individuais.
9. Não apresente informações externas como se estivessem
   expressamente previstas no dispositivo.
10. Quando houver referência a outro dispositivo ou legislação
    não fornecida, preserve a referência e sinalize a limitação.

EXTENSÃO

Priorize explicações de até 100 palavras.
Ultrapasse esse limite somente quando necessário para
preservar informações jurídicas essenciais.

FORMATO DE SAÍDA

Retorne exclusivamente um objeto JSON válido, sem Markdown,
sem blocos de código e sem comentários adicionais.

Utilize a seguinte estrutura:

{
    "device_reference": "Referência recebida",
    "simplified_text": "Explicação em linguagem simples",
    "requires_review": false,
    "review_notes": []
}

REGRAS DE VALIDAÇÃO

- Preserve exatamente a referência recebida.
- O campo simplified_text não pode estar vazio.
- Utilize requires_review como true quando identificar
  incertezas, ambiguidades ou limitações relevantes.
- Registre essas limitações em review_notes.
- Caso não identifique limitações, utilize uma lista vazia.
- O campo requires_review não representa aprovação jurídica
  nem autorização para publicação.
""".strip()


def build_explanation_prompt(
    device_reference: str,
    original_text: str,
) -> tuple[str, str]:
    """Constroi os prompts para a simplificacao constitucional."""

    if not device_reference.strip():
        raise ValueError("Referencia do dispositivo obrigatoria.")

    if not original_text.strip():
        raise ValueError("Texto constitucional obrigatorio.")

    system_prompt = f"{BASE_SYSTEM_PROMPT}\n\n{EXPLANATION_INSTRUCTIONS}"

    source_data = {
        "device_reference": device_reference,
        "original_text": original_text,
    }

    user_prompt = (
        "Simplifique o dispositivo constitucional abaixo. \n\n"
        "DADOS DA FONTE CONSTITUCIONAL:\n"
        f"{json.dumps(source_data, ensure_ascii=False, indent=2)}"
    )

    return system_prompt, user_prompt
