"""Prompt para simplificacao de dispositivos constitucionais."""

import json

from app.prompts.base import BASE_SYSTEM_PROMPT

EXPLANATION_INSTRUCTIONS = """
TAREFA

Produza uma explicação em linguagem simples do dispositivo
constitucional fornecido.

A explicação deve permitir que uma pessoa sem formação jurídica
compreenda o conteúdo, o alcance e as condições do dispositivo.

PROCESSO DE SIMPLIFICAÇÃO

1. Identifique a ideia central do dispositivo.

2. Identifique todos os elementos juridicamente relevantes,
   incluindo, quando aplicáveis:

   - Direitos, deveres, garantias e princípios.
   - Titulares dos direitos.
   - Responsáveis pelo cumprimento dos deveres.
   - Condições, requisitos e procedimentos.
   - Limites, restrições e exceções.
   - Finalidades e objetivos.
   - Referências a outros dispositivos ou normas.

3. Organize esses elementos em uma explicação coerente,
   utilizando linguagem acessível.

4. Compare a explicação produzida com o texto original
   antes de retornar a resposta.

5. Corrija omissões, ambiguidades e alterações de significado
   identificadas durante essa comparação.

REGRAS ESPECÍFICAS

1. Explique os direitos, deveres, garantias ou princípios
   efetivamente presentes no texto.

2. Preserve os sujeitos, condições, limites e exceções.

3. Não omita elementos complementares que ampliem,
   delimitem ou esclareçam o alcance do dispositivo.

4. Preserve a relação entre direitos, deveres,
   condições, exceções e finalidades.

5. Utilize frases curtas e vocabulário cotidiano.

6. Evite repetir integralmente o texto constitucional.

7. Utilize equivalências semânticas quando elas facilitarem
   a compreensão sem alterar o significado jurídico.

8. Quando um termo técnico for indispensável, explique-o
   brevemente no próprio texto.

9. Não amplie nem restrinja o alcance do dispositivo.

10. Não acrescente exemplos práticos ou glossários nesta tarefa.

11. Não confunda direitos previstos na Constituição com
    garantias de resultados individuais.

12. Não transforme objetivos, princípios ou diretrizes
    em obrigações específicas não previstas na fonte.

13. Não apresente informações externas como se estivessem
    expressamente previstas no dispositivo.

14. Quando houver referência a outro dispositivo ou legislação
    não fornecida, preserve a referência e sinalize a limitação.

15. Não apresente como absoluta uma regra que possua
    condições, restrições ou exceções.

16. Não utilize expressões vagas que eliminem distinções
    juridicamente relevantes presentes no texto original.

EXTENSÃO

Priorize explicações de até 100 palavras.

Ultrapasse esse limite somente quando necessário para
preservar informações jurídicas essenciais.

Não omita condições, exceções, finalidades ou outros
elementos relevantes apenas para respeitar esse limite.

AUTOVERIFICAÇÃO

Antes de retornar a resposta, verifique:

1. A ideia central foi preservada?

2. Todos os elementos juridicamente relevantes
   estão representados na explicação?

3. Algum direito, dever, condição, finalidade
   ou exceção foi omitido?

4. Alguma expressão alterou o alcance do dispositivo?

5. Alguma afirmação depende de informações externas
   não fornecidas?

6. A explicação pode induzir o leitor a acreditar
   na existência de uma garantia não prevista?

7. A linguagem é suficientemente clara para uma pessoa
   sem formação jurídica?

Corrija os problemas identificados antes de retornar
a resposta.

Quando uma limitação relevante não puder ser resolvida
com a fonte fornecida, registre-a nos campos de revisão.

Não inclua o processo de autoverificação na resposta final.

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

- Não utilize observações genéricas como substituto
  para a identificação de problemas concretos.

- Não acrescente campos não previstos na estrutura.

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
