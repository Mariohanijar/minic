# Fontes e transparência da implementação

O código deste projeto foi escrito nesta sessão com assistência de IA
(OpenAI Codex), a partir da lauda fornecida. Isso inclui gramáticas,
reconhecedores, conversão para FNC, CLI, testes e texto inicial do relatório.
Não é correto apresentá-lo como escrito integralmente pelos quatro estudantes
sem assistência. A equipe deve revisar, compreender, modificar quando necessário
e identificar sua participação efetiva antes de entregar, observando as regras
do professor. Não se afirma que a equipe já realizou essa revisão.

Não foram copiados arquivos, funções ou blocos de código das fontes abaixo.
As adaptações são **conceituais** dos algoritmos clássicos e estão assinaladas
nos cabeçalhos dos módulos pertinentes. Originalidade da implementação não
significa que os algoritmos clássicos tenham sido inventados neste projeto.

| Fonte | Uso e trechos relacionados |
| --- | --- |
| Cornell, Top down LL parsing, 2026 | Conceitos de previsão, FIRST/FOLLOW, fatoração e eliminação de recursão à esquerda em `grammar.py` e `predictive.py`. Código e exemplos do recorte escritos aqui. |
| OpenDSA, CYK Parsing, 2026 | Recorrência de programação dinâmica e critério de aceitação em `cyk.py`. Índices, testemunhas e implementação escritos aqui. |
| Chris Pollett, Chomsky Normal Form, 2020 | Sequência conceitual das transformações em `cnf.py`. O código de conjuntos, snapshots e auxiliares foi escrito aqui. |
| Python Software Foundation, documentação Python 3.12 | APIs gerais de `re`, `argparse`, `json`, `csv`, `unittest`, `pathlib`, `itertools` e geradores. Nenhuma biblioteca executa a análise sintática. |
| ABNT NBR 14724, 2024, disponibilizada pela UFPB | Referência de apresentação do relatório, margens, fonte e espaçamento. Não há transcrição de texto normativo. |
| Lauda de Daniel Souza, 25 nov. 2026 | Requisitos, critérios de avaliação, prazo e escopo de equipe de quatro integrantes. |

## Referências

CORNELL UNIVERSITY. **Top-down (LL) parsing**. CS 4120, Spring 2026.
Disponível em: https://www.cs.cornell.edu/courses/cs4120/2026sp/notes/topdown/.
Acesso em: 28 nov. 2026.

OPEN DSA PROJECT CONTRIBUTORS. **CYK Parsing**. CS4114 Formal Languages and
Automata, 2026. Disponível em:
https://opendsa-server.cs.vt.edu/ODSA/Books/PIFLA/html/CYKParsing.html.
Acesso em: 28 nov. 2026.

POLLETT, Chris. **Chomsky Normal Form**. San José State University, 18 mar. 2020.
Disponível em: https://www.cs.sjsu.edu/~pollett/154.1.20s/Lec20200318.html.
Acesso em: 28 nov. 2026.

PYTHON SOFTWARE FOUNDATION. **Python 3.12 documentation**. Disponível em:
https://docs.python.org/3.12/. Acesso em: 28 nov. 2026.

ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. **ABNT NBR 14724**: informação e
documentação: trabalhos acadêmicos: apresentação. Rio de Janeiro: ABNT, 2024.
Disponível em: https://www.ccs.ufpb.br/coordfarm/wp-content/uploads/sites/21/sites/454/2026/03/ABNT_NBR_14724_2024-1.pdf.
Acesso em: 28 nov. 2026. Cópia disponibilizada pela UFPB. Não foi fornecido
modelo específico do CESUPA.

SOUZA, Daniel. **Projeto Pesquisa e Implementação de Autômatos e Compiladores
AV2 Parte 2**. Lauda disponibilizada à turma, 25 nov. 2026.

OPENAI. **Codex**. Ferramenta de inteligência artificial utilizada como
assistência à produção de código e documentação. Uso em: 28 nov. 2026.
