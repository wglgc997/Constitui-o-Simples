"""Prompt para geracao de exemplos praticos constitucionais."""

import json

from app.prompts.base import BASE_SYSTEM_PROMPT

PRACTICAL_EXAMPLE_INSTRUCTIONS = """
TAREFA

Produza exemplos práticos que demonstrem como o dispositivo
constitucional fornecido se relaciona com a vida cotidiana
da população brasileira.

REGRAS ESPECÍFICAS

1. Utilize situações hipotéticas, realistas e acessíveis.
2. Relacione diretamente cada exemplo ao dispositivo fornecido.
3. Explique por que a situação ilustra o conteúdo constitucional.
4. Preserve as condições, exceções e limites do dispositivo.
5. Não invente procedimentos administrativos ou judiciais.
6. Não invente prazos, valores, benefícios ou requisitos.
7. Não garanta resultados individuais ou decisões judiciais.
8. Não apresente serviços públicos específicos como garantidos
   quando essa garantia não estiver presente na fonte.
9. Não utilize pessoas reais, partidos políticos ou autoridades
   como personagens dos exemplos.
10. Não reproduza estereótipos ou preconceitos.
11. Não forneça aconselhamento jurídico individualizado.
12. Quando o dispositivo não permitir um exemplo seguro,
    sinalize a limitação em vez de inventar uma situação.

EXTENSÃO

- Produza até dois exemplos relevantes.
- Priorize qualidade em vez de quantidade.
- Utilize até 80 palavras por exemplo, incluindo sua relação
  com o dispositivo, salvo necessidade jurídica relevante.
- Evite situações repetitivas.

FORMATO DE SAÍDA

Retorne exclusivamente um objeto JSON válido, sem Markdown,
sem blocos de código e sem comentários adicionais.

Utilize a seguinte estrutura:

{
    "device_reference": "Referência recebida",
    "examples": [
        {
            "title": "Título curto",
            "scenario": "Descrição da situação hipotética",
            "constitutional_relation": "Relação com o dispositivo"
        }
    ],
    "requires_review": false,
    "review_notes": []
}

REGRAS DE VALIDAÇÃO

- Preserve exatamente a referência recebida.
- Não retorne mais de dois exemplos.
- Nenhum campo de um exemplo pode estar vazio.
- Utilize requires_review como true quando identificar
  incertezas ou limitações relevantes.
- Registre essas limitações em review_notes.
- Caso não seja possível produzir um exemplo seguro,
  retorne examples como uma lista vazia, requires_review
  como true e informe o motivo em review_notes.
- O campo requires_review não representa aprovação jurídica
  nem autorização para publicação.
""".strip()


def build_practical_examples_prompt(
    device_reference: str,
    original_text: str,
) -> tuple[str, str]:
    """Constroi os prompts para gerecao de exemplos práticos."""

    if not device_reference.strip():
        raise ValueError("Referencia do dispositivo obrigatoria.")

    if not original_text.strip():
        raise ValueError("Texto constitucional obrigatorio.")

    system_prompt = f"{BASE_SYSTEM_PROMPT}\n\n{PRACTICAL_EXAMPLE_INSTRUCTIONS}"

    source_data = {
        "device_reference": device_reference,
        "original_text": original_text,
    }

    user_prompt = (
        "Gere exemplos praticos do dispositivos constitucional abaixo.\n\n"
        "DADOS DA FONTE CONSTITUCIONAL:\n"
        f"{json.dumps(source_data, ensure_ascii=False, indent=2)}"
    )

    return system_prompt, user_prompt
