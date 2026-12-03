# Conferência da lauda — equipe de quatro integrantes

| Requisito | Onde conferir |
| --- | --- |
| Recorte delimitado; ALGUMA proibida | MiniC descrita no README e na seção 2 do relatório |
| Tokens iguais nos três métodos | `minic/service.py`, tupla calculada uma vez |
| Léxico integrado | `minic/lexer.py`, tokens com lexema/linha/coluna |
| Lógica própria, sem bibliotecas sintáticas | `minic/`, biblioteca padrão apenas; FONTES.md |
| GLC de referência e adaptações | `grammar.py`, `gramaticas/` e apêndices A/B |
| Equivalência das linguagens | Seção 7; testes não substituem o argumento |
| Função por não terminal preditivo | `predictive.py`; teste automatizado de cobertura |
| Lookahead sem retorno; remoção de recursão e fatoração | `ll1_data`, `choose`, gramática PREDICTIVE |
| Mostrar chamadas, produções, consumo | `--passos` no preditivo |
| Guardar/restaurar posição no backtracking | `saved`, `restauracao`, `retorno_token` |
| Retomar também após falha posterior | Geradores; exemplo if/else; teste S0 → A NUM |
| Entrada válida com consumo, falha e alternativa correta | `x = 1;`, chamada antes da atribuição |
| Ausência de recursão à esquerda/ciclos sem consumo | Gramáticas descendentes e verificação de pares ativos |
| CYK com FNC equivalente | Conversão direta da referência, validação estrutural |
| A → BC / A → a; exceção do vazio | `cnf.validate`; S0 não ocorre em lados direitos |
| Base, todas as divisões e símbolo inicial no trecho total | `cyk.recognize`, `--tabela`, `--celula` |
| Tabela e explicação de combinação | Testemunhas, T[1,4], seção 9 |
| Pelo menos 3 válidas e 2 inválidas | 12 válidas e 11 inválidas sintáticas, mais erro léxico |
| Tokens/esperado/obtido por método | `evidencias/resultados.csv` e JSON; relatório tabela 1 e apêndice C |
| Prefixo válido com tokens extras; consumo completo | I02; também 35 programas com RP extra |
| Mesma entrada válida e inválida nos três | `python main.py demo` |
| Explicar conceitos, vantagens e limitações | Seções 3 a 7 e roteiro de apresentação |
| Apresentação até 15 minutos | `ROTEIRO_APRESENTACAO.md` |
| PDF com identificação, pesquisa, gramáticas, testes, passos e fontes | `Relatorio_MiniC_AV2.pdf` |
| ZIP separado com fonte, entradas e README | `entrega/MiniC_AV2_Codigo.zip` |
| Link GitHub acessível ao professor | Repositório público: https://github.com/Mariohanijar/minic |
| Fontes, adaptações e autoria transparente | `FONTES.md`, cabeçalhos e seção 11 |
| TDS | Não exigida para quatro integrantes |

A menção da lauda a “quatro casos” do CYK não enumera os casos. A entrega
cobre vazio, um token, não vazia válida e não vazia inválida, além dos tipos
de combinação da tabela. A equipe deve confirmar a terminologia usada em aula.
