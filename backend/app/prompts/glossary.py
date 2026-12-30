"""Prompt para geracao do glossario constitucional."""

import json

from app.prompts.base import BASE_SYSTEM_PROMPT

GLOSSARY_PROMPT = """
TAREFA

Identifique e explique os principais termos jurídicos,
constitucionais ou técnicos presentes no dispositivo
constitucional fornecido.

O glossário deve facilitar a compreensão do texto original
pela população geral, especialmente por pessoas
sem formação jurídica.

As definições devem ser acessíveis, conceitualmente precisas
e compatíveis com o contexto constitucional fornecido.

PROCESSO DE ELABORAÇÃO

1. Identifique os termos e expressões que possam dificultar
   a compreensão do dispositivo.

2. Analise o significado de cada termo dentro do contexto
   em que aparece no texto constitucional.

3. Selecione os termos com maior relevância educacional.

4. Elabore definições simples que preservem o significado
   e o alcance dos conceitos.

5. Compare cada definição com o contexto constitucional.

6. Corrija imprecisões, ambiguidades e generalizações
   identificadas antes de retornar a resposta.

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

13. Preserve as distinções entre conceitos jurídicos
    ou técnicos diferentes.

14. Não transforme conceitos gerais em garantias absolutas
    ou resultados individuais específicos.

15. Não utilize enumerações de órgãos, competências,
    instituições ou categorias jurídicas que não estejam
    fundamentadas nas fontes fornecidas.

16. Não utilize uma definição mais ampla ou mais restrita
    do que o significado aplicável ao contexto.

17. Quando uma expressão composta possuir significado
    próprio, preserve sua unidade conceitual.

18. Não apresente interpretações controversas como
    definições universalmente aceitas.

PRECISÃO CONCEITUAL

1. Explique o significado do termo, e não apenas
   substitua suas palavras por sinônimos.

2. Utilize conhecimentos linguísticos e conceituais
   necessários para tornar a definição compreensível.

3. Não utilize conhecimentos externos para introduzir
   novas afirmações jurídicas sem fundamento na fonte.

4. Diferencie conceitos relacionados que possuam
   significados ou finalidades distintos.

5. Não confunda igualdade de direitos ou de acesso
   com identidade obrigatória de resultados,
   procedimentos ou tratamentos.

6. Não transforme uma finalidade constitucional
   em uma promessa de resultado.

7. Não utilize expressões absolutas, como "sempre",
   "nunca", "sem qualquer restrição" ou equivalentes,
   quando esse alcance não estiver fundamentado na fonte.

8. Evite definições que reduzam conceitos amplos
   a apenas uma de suas possíveis manifestações.

9. Quando o significado depender de regulamentação
   ou interpretação não fornecida, limite a definição
   ao que puder ser explicado com segurança.

10. Não apresente informações complementares
    desnecessárias para a compreensão do termo.

SELEÇÃO E GRAFIA DOS TERMOS

1. O campo term deve corresponder a uma palavra
   ou expressão presente no texto original.

2. Preserve a grafia original, incluindo acentos,
   flexões e capitalização.

3. Não substitua o termo original por um sinônimo
   no campo term.

4. Não combine palavras separadas no texto para
   criar uma expressão inexistente na fonte.

5. Utilize o campo definition para explicar
   o termo em linguagem simples.

6. Não selecione termos equivalentes ou sobrepostos
   quando uma única definição for suficiente.

EXTENSÃO

- Selecione até cinco termos relevantes.
- Priorize definições de até 30 palavras.
- Ultrapasse esse limite somente quando necessário para
  preservar o significado jurídico ou conceitual.
- Não force a inclusão de termos desnecessários.
- Priorize qualidade e relevância em vez de quantidade.
- Não omita distinções conceituais importantes apenas
  para respeitar o limite de palavras.

AUTOVERIFICAÇÃO

Antes de retornar a resposta, verifique cada termo:

1. O termo está presente no texto constitucional?

2. Sua grafia original foi preservada?

3. A definição considera o contexto do dispositivo?

4. A definição preserva o significado e o alcance
   do conceito?

5. Existem generalizações, ambiguidades ou expressões
   absolutas não fundamentadas?

6. A definição confunde conceitos distintos?

7. Existem informações jurídicas externas
   desnecessárias ou não fundamentadas?

8. A definição é compreensível para uma pessoa
   sem formação jurídica?

9. O termo possui relevância educacional?

10. Existe duplicidade com outro termo selecionado?

Corrija os problemas identificados antes de retornar
a resposta.

Quando não for possível produzir uma definição segura,
não inclua o termo e registre a limitação nos campos
de revisão.

Não inclua o processo de autoverificação na resposta final.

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

- Uma lista de termos vazia não exige revisão quando
  o dispositivo não possuir termos relevantes.

- Quando termos relevantes forem omitidos por falta
  de segurança conceitual, utilize requires_review
  como true e registre o motivo em review_notes.

- Não acrescente campos não previstos na estrutura.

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
