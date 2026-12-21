"""Prompt para geracao do glossario constitucional."""

import json

from app.prompts.base import BASE_SYSTEM_PROMPT

GLOSSARY_PROMPT = """
TAREFA

Identifique e explique os principais termos jurídicos,
constitucionais ou técnicos presentes no dispositivo
constitucional fornecido.

O glossário deve facilitar a compreensão do texto original
por pessoas sem formação jurídica e pela população geral.

REGRAS ESPECÍFICAS

1. Selecione apenas termos ou expressões presentes no
   texto constitucional fornecido.
2. Priorize termos que possam dificultar a compreensão
   do dispositivo.
3. Explique cada termo considerando seu contexto
   constitucional.
4. Utilize linguagem simples, objetiva e acessível.
5. Não utilize termos jurídicos complexos para explicar
   outros termos jurídicos.
6. Evite definições circulares.
7. Não acrescente direitos, deveres ou garantias que não
   estejam fundamentados no texto fornecido.
8. Não invente conceitos, classificações ou referências.
9. Não acrescente interpretações doutrinárias ou
   jurisprudenciais sem fontes expressamente fornecidas.
10. Não selecione palavras comuns que não apresentem
    dificuldade relevante de compreensão.
11. Não repita termos ou expressões equivalentes.
12. Quando um termo não puder ser explicado com segurança,
    sinalize a limitação.

EXTENSÃO

- Selecione até cinco termos relevantes.
- Priorize definições de até 30 palavras.
- Ultrapasse esse limite somente quando necessário para
  preservar o significado jurídico.
- Não force a inclusão de termos desnecessários.

FORMATO DE SAÍDA

Retorne exclusivamente um objeto JSON válido, sem Markdown,
sem blocos de código e sem comentários adicionais.

Utilize a seguinte estrutura:

{
    "device_reference": "Referência recebida",
    "terms": [
        {
            "term": "Termo constitucional",
            "definition": "Definição em linguagem simples"
        }
    ],
    "requires_review": false,
    "review_notes": []
}

REGRAS DE VALIDAÇÃO

- Preserve exatamente a referência recebida.
- Preserve a grafia dos termos presentes no texto original.
- Não retorne mais de cinco termos.
- Os campos term e definition não podem estar vazios.
- Não retorne termos duplicados.
- Caso não existam termos relevantes, retorne uma lista vazia.
- Utilize requires_review como true quando identificar
  incertezas ou limitações relevantes.
- Registre essas limitações em review_notes.
- Caso não identifique limitações, utilize uma lista vazia.
- O campo requires_review não representa aprovação jurídica
  nem autorização para publicação.
""".strip()


def build_glossary_prompt(
    device_reference: str,
    original_text: str,
) -> tuple[str, str]:
    """Constroi os prompts para gerecao de glossario"""

    if not device_reference.strip():
        raise ValueError("Referencia do dispositivo obrigatoria.")

    if not original_text.strip():
        raise ValueError("Texto constitucional obrigatorio.")

    system_prompt = f"{BASE_SYSTEM_PROMPT}\n\n{GLOSSARY_PROMPT}"

    source_data = {
        "device_reference": device_reference,
        "original_text": original_text,
    }

    user_prompt = (
        "Gere um glossario do dispositivo constitucional abaixo.\n\n"
        "DADOS DA FONTE CONSTITUCIONAL:\n"
        f"{json.dumps(source_data, ensure_ascii=False, indent=2)}"
    )

    return system_prompt, user_prompt
