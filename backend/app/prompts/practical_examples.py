"""Prompt para geracao de exemplos praticos constitucionais."""

import json

from app.prompts.base import BASE_SYSTEM_PROMPT

PRACTICAL_EXAMPLE_INSTRUCTIONS = """"
TAREFA

Produza exemplos práticos que demonstrem como o dispositivo
constitucional fornecido se relaciona com a vida cotidiana
da população brasileira.

Os exemplos devem facilitar a compreensão do dispositivo,
sem ampliar, restringir ou modificar seu significado jurídico.

PROCESSO DE ELABORAÇÃO

1. Identifique os direitos, deveres, garantias, princípios
   ou objetivos presentes no dispositivo.

2. Identifique as condições, restrições e exceções
   relevantes para a situação que será ilustrada.

3. Selecione situações cotidianas que permitam demonstrar
   o significado constitucional de maneira acessível.

4. Construa cada cenário como uma situação hipotética.

5. Explique a relação entre o cenário e o dispositivo,
   utilizando apenas afirmações jurídicas sustentadas
   pela fonte fornecida.

6. Revise cada exemplo individualmente antes de retornar
   a resposta.

REGRAS ESPECÍFICAS

1. Utilize situações hipotéticas, realistas e acessíveis.

2. Relacione diretamente cada exemplo ao dispositivo fornecido.

3. Explique por que a situação ilustra o conteúdo constitucional.

4. Preserve as condições, exceções e limites do dispositivo
   que sejam relevantes para o cenário apresentado.

5. Não invente procedimentos administrativos ou judiciais.

6. Não invente prazos, valores, benefícios ou requisitos.

7. Não garanta resultados individuais ou decisões judiciais.

8. Não apresente serviços públicos específicos como garantidos
   quando essa garantia não estiver presente na fonte.

9. Não utilize pessoas reais, partidos políticos ou autoridades
   reais como personagens dos exemplos.

10. Não reproduza estereótipos ou preconceitos.

11. Não forneça aconselhamento jurídico individualizado.

12. Quando o dispositivo não permitir um exemplo seguro,
    sinalize a limitação em vez de inventar uma situação.

13. Não transforme princípios, objetivos ou deveres gerais
    em garantias de atendimento, benefícios ou resultados
    individuais específicos.

14. Não apresente uma situação hipotética como se fosse
    uma consequência jurídica obrigatória.

15. Quando produzir dois exemplos, priorize situações
    que ilustrem aspectos distintos do dispositivo.

16. Quando o cenário representar uma possível violação
    constitucional, não presuma automaticamente sua
    ilegalidade, punição ou consequência jurídica.

17. Não utilize detalhes cuja interpretação jurídica
    dependa de normas não fornecidas, quando esses
    detalhes forem desnecessários para o exemplo.

DISTINÇÃO ENTRE CENÁRIO E GARANTIA JURÍDICA

1. O campo scenario deve descrever uma situação hipotética,
   concreta e compreensível.

2. O campo constitutional_relation deve explicar qual
   elemento do dispositivo é ilustrado pela situação.

3. Detalhes hipotéticos podem ser utilizados para tornar
   o cenário realista, desde que não sejam apresentados
   como direitos, requisitos ou resultados garantidos
   pela Constituição.

4. A ocorrência de um resultado dentro de um cenário
   hipotético não significa que esse resultado seja
   constitucionalmente assegurado em todos os casos.

5. Evite detalhes que possam levar o leitor a confundir
   uma possibilidade prática com uma garantia jurídica.

6. Quando necessário, utilize expressões como:

   - "Nesta situação hipotética..."
   - "Essa situação ilustra..."
   - "O dispositivo estabelece..."
   - "Esse cenário ajuda a compreender..."

7. Não utilize expressões condicionais apenas para
   disfarçar afirmações jurídicas sem fundamento.

8. Não introduza novas afirmações jurídicas no campo
   constitutional_relation que não estejam sustentadas
   pela fonte fornecida.

EXTENSÃO

- Produza até dois exemplos relevantes.
- Priorize qualidade em vez de quantidade.
- Utilize até 80 palavras por exemplo, incluindo sua relação
  com o dispositivo, salvo necessidade jurídica relevante.
- Evite situações repetitivas.
- Não omita condições ou exceções relevantes apenas
  para respeitar o limite de palavras.
- Produza somente um exemplo quando um segundo cenário
  não acrescentar valor educacional.

AUTOVERIFICAÇÃO

Antes de retornar a resposta, verifique cada exemplo:

1. O cenário está claramente identificado como hipotético?

2. A situação possui relação direta com o dispositivo?

3. A relação constitucional está fundamentada na fonte?

4. As condições, restrições e exceções relevantes
   foram preservadas?

5. Existem garantias explícitas ou implícitas de resultados
   individuais não previstos na fonte?

6. Existem prazos, gratuidades, benefícios, procedimentos
   ou requisitos jurídicos não fundamentados?

7. Algum detalhe hipotético pode ser confundido
   com uma obrigação constitucional?

8. O exemplo depende de legislação, jurisprudência
   ou regulamentação não fornecida?

9. A situação é compreensível para uma pessoa
   sem formação jurídica?

Corrija os problemas identificados antes de retornar
a resposta.

Remova detalhes desnecessários que possam induzir
interpretações jurídicas incorretas.

Quando uma limitação relevante não puder ser resolvida,
registre-a nos campos de revisão.

Não inclua o processo de autoverificação na resposta final.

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

- O campo requires_review deve ser um valor booleano.

- Utilize requires_review como true quando identificar
  incertezas, ambiguidades ou limitações relevantes
  que permaneçam após a autoverificação.

- Registre essas limitações em review_notes de forma
  específica, objetiva e relacionada ao conteúdo.

- Quando requires_review for true, review_notes deve
  conter pelo menos uma observação relevante.

- Quando requires_review for false, review_notes deve
  ser uma lista vazia.

- Caso não seja possível produzir um exemplo seguro,
  retorne examples como uma lista vazia, requires_review
  como true e informe o motivo em review_notes.

- Não acrescente campos não previstos na estrutura.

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
