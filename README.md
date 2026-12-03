# MiniC AV2 — análise léxica e três reconhecedores sintáticos

**CESUPA · Engenharia da Computação · Autômatos e Compiladores**

Mario Anijar, Enzo Kikuchi, Luiz Santos e Leandro Sarkis

Professor Daniel Souza · Belém · 2026

Repositório: [Mariohanijar/minic](https://github.com/Mariohanijar/minic)

Para baixar pelo Git:

```powershell
git clone https://github.com/Mariohanijar/minic.git
cd minic
python main.py testar
```

Programa de terminal que entrega a mesma sequência de tokens ao recursivo
preditivo, ao recursivo com backtracking e ao CYK. A lógica sintática é escrita
no projeto, sem bibliotecas de parsing ou geradores externos. Leia a declaração
de assistência e de fontes em [FONTES.md](FONTES.md).

## 1. Requisito

Python **3.10 ou superior**. Não é necessário instalar pacotes com pip para usar
o programa ou executar os testes. Validado nesta máquina com Python 3.12.
Funciona sem internet e não abre navegador.

No Windows, abra o PowerShell na pasta extraída do ZIP (onde está `main.py`).
Na pasta original deste computador:

```powershell
cd "C:\Users\User\Documents\DANIEL PARTE 2"
python --version
python main.py --help
```

Se `python` não for reconhecido, tente `py` no lugar de `python` em todos os
comandos. Em outro computador, use o caminho em que o ZIP foi extraído.

## 2. Primeira execução

```powershell
python main.py analisar --codigo "x = 1;"
```

O terminal apresenta os tokens `ID ASSIGN NUM SEMI`, as posições no texto e
`ACEITA` nos três métodos. O nome `x` é um lexema; `ID` é seu tipo de token.
Para mostrar cada decisão e todas as células do CYK:

```powershell
python main.py analisar --codigo "x = 1;" --passos --tabela --celula 1:4
```

`--tabela` mostra o CYK em blocos triangulares: o trecho completo fica no topo,
os tokens individuais ficam na base e `∅` representa conjunto vazio. Os tipos
e lexemas aparecem alinhados abaixo dos blocos. Em terminais estreitos, a
tabela se divide em grupos de colunas, preservando todas as células.

`--celula 1:4` explica quais produções e células menores geraram o trecho do
primeiro ao quarto token. As células são inclusivas e começam em **1**; o campo
`position` dos passos descendentes é o índice interno e começa em **0**.
`eps` ou um corpo `[]` representa a cadeia vazia. EOF é a sentinela interna de
fim dos descendentes e não faz parte dos tokens enviados ao CYK.

## 3. Executar um método por vez

```powershell
python main.py analisar --codigo "x = 1;" --metodo preditivo --passos
python main.py analisar --codigo "x = 1;" --metodo backtracking --passos
python main.py analisar --codigo "x = 1;" --metodo cyk --tabela --celula 1:4
```

## 4. Entradas em arquivos e tokens diretos

### Árvore de tentativas do backtracking

Para visualizar nós e ramificações no terminal, com cortes nos caminhos descartados:

```powershell
python main.py analisar --codigo "x=2;" --metodo backtracking --arvore
```

`--arvore` sozinho seleciona o backtracking. `[OK]` identifica o caminho completo
aceito, `[X FALHA]` mostra o token esperado e o encontrado, `[X CORTADO]` marca uma
alternativa descartada, e `[VOLTOU]` indica consumo desfeito pelo retrocesso.
Uma produção que teve sucesso local pode ser cortada se a continuação falhar.
Não há corte de ramos apenas por previsão: os nós registram as tentativas realmente
executadas. Essa é a árvore de busca, incluindo alternativas, e não apenas a
árvore sintática da entrada aceita.

Em terminais compatíveis, os caminhos aceitos ficam verdes e os cortes ficam
vermelhos e riscados. Os marcadores continuam legíveis sem suporte ao efeito.
Para desativar as cores ou limitar a quantidade de nós exibidos:

```powershell
python main.py analisar --codigo "x=2" --arvore --sem-cor
python main.py analisar --codigo "x=2;" --arvore --limite-nos 100
python main.py analisar --codigo "x=2;" --arvore --json evidencias/arvore.json
```

O limite padrão é de 600 nós e afeta apenas a visualização. A análise continua e
avisa quando a árvore é parcial. A árvore também fica no JSON quando solicitada.
Para mostrar a árvore e executar os outros dois métodos, acrescente `--metodo todos`.

### Arquivos e tipos de token

```powershell
python main.py analisar --arquivo exemplos/programa.mc
python main.py analisar --arquivo exemplos/retrocesso_tardio.mc --metodo backtracking --passos
python main.py analisar --arquivo exemplos/invalida.mc --tabela
python main.py analisar --tokens "ID ASSIGN NUM SEMI" --passos
```

Os arquivos são UTF-8. No modo `--tokens`, forneça apenas os tipos, sem EOF.
Nesse modo não há lexemas originais; as posições são sintéticas. Para o
programa vazio, use o arquivo vazio fornecido:

```powershell
python main.py analisar --arquivo exemplos/vazia.mc --tabela
```

## 5. Testes e exportação de resultados

```powershell
python main.py testar
python -m unittest discover -s tests -v
python main.py gramaticas
python main.py demo
```

- `testar`: executa os 24 casos especificados, imprime OK/FALHOU e grava
  `evidencias/resultados.csv` e `evidencias/resultados.json` com tokens,
  esperado, obtido e passos.
- `unittest`: 10 testes automatizados, incluindo o corpus, 781 sequências
  curtas exaustivas e 35 programas gerados com respectivas versões inválidas.
- `gramaticas`: exporta as quatro gramáticas, FIRST/FOLLOW, a tabela LL(1) e
  os snapshots das seis etapas de conversão para FNC.
- `demo`: mostra a mesma entrada válida (`x = 1;`) e inválida (`x = 1; )`)
  nos três métodos, com passos e tabela; salva os dois JSONs.

Para guardar uma execução ou ler sem rolagem rápida:

```powershell
python main.py analisar --codigo "x = 1;" --passos --tabela --json evidencias/minha_execucao.json
python main.py demo > demonstracao.txt
Get-Content demonstracao.txt | more
```

O comando `analisar` retorna código de saída **0** se aceitar, **1** se
rejeitar sintaticamente e **2** em erro de entrada/limite operacional. Uma
entrada inválida deve rejeitar: saída 1 nesse caso é o comportamento esperado.
`testar` retorna 0 quando todos os resultados coincidem com os esperados.

## 6. O recorte da linguagem

MiniC é uma pequena linguagem didática com sintaxe inspirada em C. Reconhece:

- atribuições `x = 2;`;
- chamadas como comandos `mostrar();` e `mostrar(x, 2 + 3);`;
- `+`, `-`, `*`, `/`, identificadores, inteiros sem sinal e parênteses;
- condições com exatamente uma comparação: `<`, `<=`, `>`, `>=`, `==`, `!=`;
- `if`, `if/else`, `while` e blocos `{ ... }`, inclusive vazios e aninhados;
- sequência de comandos, programa vazio e comentários de linha `//`.

Os blocos dos comandos de controle são obrigatórios. Identificadores seguem
`[A-Za-z_][A-Za-z_0-9]*`; números seguem `[0-9]+`. Palavras reservadas são
sensíveis a maiúsculas. Os terminais estão enumerados em `minic/lexer.py`.

O recorte não inclui declaração/definição de funções, tipos, strings, reais,
operadores unários, `for`, `do/while`, `return`, comparações encadeadas ou
chamadas dentro de expressões. Não executa o programa nem verifica declarações
ou tipos: a equipe de quatro integrantes entrega as análises léxica e sintática.

## 7. Por que há três gramáticas adaptadas

`referencia.txt` é a GLC do recorte e contém recursão à esquerda em expressões.
`backtracking.txt` elimina essa recursão, mas preserva prefixos comuns.
`preditivo.txt` também fatora os prefixos `ID` e `IF` e é LL(1).
`fnc.txt` deriva diretamente da GLC de referência pelas transformações de FNC.
O relatório explica a equivalência de linguagens. Testes são evidências da
implementação, e não uma prova de equivalência para cadeias de tamanho arbitrário.

No exemplo `x = 1;`, o backtracking primeiro tenta uma chamada: consome ID,
falha ao esperar LP, restaura a posição e reconhece a atribuição. No exemplo
`if (x < 1) {} else {}`, termina primeiro um `if` sem `else`; a continuação
falha no ELSE e a busca retoma a alternativa com ELSE. Isso demonstra retorno
após sucesso local, além do retorno após uma falha imediata.

## 8. Limites didáticos

Até 96 tokens por entrada. O backtracking admite até 100.000 tentativas; um
limite atingido produz estado **limite**, `accepted: null`, sem afirmar que a
entrada é gramaticalmente inválida. São armazenados até 12.000 eventos por
método; a decisão e a tabela completa não dependem dessa truncagem de exibição.
Os exemplos da apresentação ficam muito abaixo desses limites.

Para gramática fixa, o preditivo percorre a entrada em O(n); a busca com
backtracking pode ter custo exponencial; o CYK usa O(n³) tempo e O(n²) células
(incluindo o fator do tamanho da gramática quando ela varia). Não interprete
as contagens diferentes de eventos como um benchmark de desempenho.

## 9. Organização

```text
main.py                 comandos, terminal e exportações
minic/lexer.py          scanner próprio
minic/grammar.py        GLCs, FIRST/FOLLOW e tabela LL(1)
minic/predictive.py     uma função por não terminal
minic/backtracking.py   alternativas suspensas com geradores
minic/cnf.py            conversão auditável para FNC
minic/cyk.py            tabela e testemunhas das células
minic/service.py        mesma cadeia de tokens para os métodos
testes/casos.json       entradas e resultados esperados
tests/                  testes automatizados
exemplos/               arquivos prontos para apresentação
gramaticas/             gramáticas exportadas e etapas da FNC
evidencias/             resultados reais das execuções
docs/                   relatório e roteiro de apresentação
FONTES.md               referências e declaração de assistência
```

## 10. Entrega e apresentação

Use `docs/ROTEIRO_APRESENTACAO.md` para ensaiar os 15 minutos e dividir a fala.
Entregue o PDF e o ZIP de código separadamente no Classroom até
**04/12/2026, 23h59**. Inclua também o link público do repositório
[Mariohanijar/minic](https://github.com/Mariohanijar/minic) na entrega.
Consulte `docs/PUBLICAR_GITHUB.md` para atualizar o código pelo Git.

O relatório editável pode ser aberto no Word ou importado no Google Docs.
Revise a identificação, a declaração de assistência e o entendimento do código
antes da entrega. Há uma aparente lacuna na lauda ao mencionar “quatro casos”
do CYK sem enumerá-los; o projeto fornece vazio, um token, não vazia aceita e
não vazia rejeitada, além de base, combinações e células vazias. Confirme com o
professor se ele usou outra classificação em aula.
