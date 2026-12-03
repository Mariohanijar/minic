# Divisão dos slides e da demonstração do código

Divisão sugerida para quatro integrantes: Enzo no descendente preditivo,
Luiz no descendente com backtracking, Mario na preparação da gramática para
o CYK e Leandro na tabela e execução do CYK. Os dois últimos apresentam
partes do mesmo método ascendente. Podem trocar os nomes mantendo as funções.

## Tempo e sequência

| Integrante | Slides | Tempo | Responsabilidade |
| --- | --- | --- | --- |
| Enzo Kikuchi | 1 e 2 | 0:00 a 3:30 | Abertura, tokens e preditivo |
| Luiz Santos | 3 e 4 | 3:30 a 6:30 | Backtracking, retorno e entrada completa |
| Mario Anijar | 5 e 6 | 6:30 a 9:30 | GLC, equivalência e conversão para FNC |
| Leandro Sarkis | 7 e 8 | 9:30 a 14:00 | CYK, células, entrada inválida e comparação |

Reservar o último minuto para troca de telas e imprevistos. O tempo inclui
as demonstrações, não é apenas a fala dos slides. Deixem o editor e o terminal
abertos antes de iniciar. Todos devem entender os três métodos.

## Enzo Kikuchi — descendente preditivo

### Slide 1 — O projeto e o fluxo da entrada

Mostrar nome do projeto, equipe e este fluxo:

```text
texto MiniC -> analisador léxico -> mesma cadeia de tokens -> três métodos
```

Usar `x = 1;` e os quatro tokens `ID ASSIGN NUM SEMI`. Informar rapidamente
o recorte: atribuições, chamadas, if/else, while, expressões e blocos. Explicar
que Python implementa o programa e MiniC é a linguagem analisada. O programa
reconhece sintaxe; não executa a atribuição. Dedicar cerca de 40 segundos à abertura.

### Slide 2 — Como o preditivo escolhe sem voltar

Colocar as regras e uma frase sobre cada conceito:

```text
Comando -> ID DepoisID
DepoisID -> LP Args RP SEMI | ASSIGN Expr SEMI
```

Depois de consumir ID, o próximo token ASSIGN determina a atribuição.
Uma função representa cada não terminal. FIRST/FOLLOW alimentam a tabela
LL(1); não deve haver duas produções na mesma célula. A gramática elimina
recursão à esquerda e fatora prefixos comuns. Para gramática fixa, tempo O(n).

### Código que deve mostrar e explicar

Abrir `minic/predictive.py`, principalmente `choose`, `eat`, `comando`,
`depois_id` e a checagem de EOF em `run`. Apontar:

- `lookahead()` consulta o próximo tipo de token;
- `choose()` seleciona uma produção pela tabela;
- `eat()` confere o token e avança `self.pos`;
- `depois_id()` chama as funções da alternativa escolhida;
- `run()` só aceita quando a cadeia terminou.

Conhecer também `ll1_data()` em `minic/grammar.py` para explicar FIRST/FOLLOW
se o professor perguntar. O nome `argparse` em main.py trata opções do terminal,
não a sintaxe de MiniC; o algoritmo sintático está em predictive.py.

### Demonstração

```powershell
python main.py analisar --codigo "x = 1;" --metodo preditivo --passos
```

Apontar a escolha ID DepoisID, a decisão por ASSIGN, o consumo de NUM e SEMI,
as produções vazias das caudas e da Lista final, e a aceitação. Não ler todas
as linhas. Uma explicação possível: “O próximo token determina a produção;
a posição avança e este método não tenta novamente alternativas anteriores.”

## Luiz Santos — descendente com backtracking

### Slide 3 — Tentar uma alternativa e retornar

Mostrar as duas alternativas na ordem em que são tentadas:

```text
Comando -> ID LP Args RP SEMI
Comando -> ID ASSIGN Expr SEMI
```

Explicar salvar posição, consumir, detectar falha, restaurar e tentar a
alternativa seguinte. Há prefixo ID comum. A gramática não tem recursão à
esquerda nem ciclos sem consumo. O custo pode ser exponencial, porque a busca
pode repetir trabalho.

### Slide 4 — O retrocesso realmente ocorre

Usar uma sequência curta e legível:

```text
x = 1;
1. salva posição 0
2. tenta chamada e consome ID
3. espera LP, encontra ASSIGN: falha
4. restaura posição 0
5. tenta atribuição, consome tudo e aceita
```

Incluir a ideia de retorno tardio: uma produção pode terminar localmente e a
continuação falhar depois. O gerador mantém as alternativas disponíveis para
esse caso. Exemplo adicional: `if (x < 1) {} else {}`. Primeiro o if sem else
tem sucesso local; o ELSE impede completar a entrada e a busca retoma a
alternativa que inclui ELSE.

### Código que deve mostrar e explicar

Abrir `minic/backtracking.py`. Em `nonterminal`, mostrar `saved = self.pos`,
o laço sobre alternativas, `yield None` e `self.pos = saved`. Explicar que o
yield suspende um sucesso local; o chamador ainda verifica a continuação.
Em `sequence`, mostrar consumo de terminal e retorno. Em `run`, mostrar
`self.pos == len(self.tokens)`: sucesso de um prefixo não basta.

### Demonstração

```powershell
python main.py analisar --codigo "x = 1;" --metodo backtracking --passos
```

Apontar os eventos tentativa, consumo de ID, falha em LP, retorno_token e
nova tentativa. A entrada válida é exatamente a mesma usada por Enzo.
Deixar este comando preparado para a pergunta sobre retorno tardio:

```powershell
python main.py analisar --arquivo exemplos/retrocesso_tardio.mc --metodo backtracking --passos
```

Se a fala estiver no limite, explicar o retorno tardio pelo slide e guardar
a execução longa para perguntas. Não percorrer todas as falhas da busca.

## Mario Anijar — ascendente, gramática e FNC

### Slide 5 — A gramática exigida pelo CYK

Explicar terminal, não terminal, produção e inicial usando uma regra real da
GLC do projeto. Informar que o CYK combina dois trechos, por isso a FNC usa:

```text
A -> B C       dois não terminais
A -> a         um terminal
S0 -> eps      exceção para a cadeia vazia
```

O inicial S0 é novo e não pode aparecer nos lados direitos. eps não é um
token. A gramática do CYK deve reconhecer as mesmas cadeias das gramáticas dos
descendentes. A GLC de referência está em `minic/grammar.py` e em
`gramaticas/referencia.txt`.

### Slide 6 — Como a conversão preserva a linguagem

Apresentar as seis etapas do código: novo inicial, remoção de epsilon fora
de S0, eliminação de unitárias, remoção de inúteis, isolamento de terminais
e binarização. Mostrar a binarização com uma produção que está no projeto:

```text
ID ASSIGN Expr SEMI

S0      -> TOK_ID BIN_053
BIN_053 -> TOK_ASSIGN BIN_054
BIN_054 -> Expr TOK_SEMI
```

TOK_ID, TOK_ASSIGN e TOK_SEMI derivam os respectivos terminais. Explicar
que os auxiliares apenas dividem a mesma sequência. Nas etapas de epsilon
e unitárias, mantêm-se todas as possibilidades originais; não basta apagar
regras. A remoção da recursão à esquerda e a fatoração dos descendentes
também preservam cadeias, embora as árvores possam mudar.

### Código que deve mostrar e explicar

Abrir `minic/cnf.py`. Em `convert`, mostrar a criação de S0, o cálculo de
anuláveis e os blocos identificados por `record`. Destacar as seções de
isolamento e binarização para relacionar com o exemplo do slide. Em `validate`,
mostrar a validação dos formatos e a proibição de S0 nos lados direitos.
Não ler o conversor inteiro; explicar o objetivo de cada etapa e detalhar
apenas um exemplo de transformação.

### Demonstração

```powershell
python main.py gramaticas
```

Abrir `gramaticas/fnc.txt` e localizar as três regras do exemplo. Mostrar
que `gramaticas/conversao_fnc.json` registra as seis etapas. Esta parte
prepara a gramática; Leandro demonstra o reconhecimento ascendente propriamente dito.

## Leandro Sarkis — ascendente, tabela CYK e resultados

### Slide 7 — Construção da tabela CYK

Mostrar os quatro tokens de `x = 1;` e uma tabela pequena com os trechos:

```text
T[1,1]: contém TOK_ID
T[2,4]: contém BIN_053
S0 -> TOK_ID BIN_053
Portanto, S0 pertence a T[1,4]: aceita.
```

Explicar que cada célula guarda um conjunto, não apenas o símbolo mostrado
no exemplo. Primeiro entram regras terminais; depois são examinados trechos
de comprimento crescente e todos os pontos de divisão. Mostrar que se aceita
apenas pelo inicial no trecho completo. Para gramática fixa, tempo O(n³) e
O(n²) células.

### Slide 8 — Erro, testes e comparação

Usar `x = 1; )`: é um prefixo válido com um token extra. Os três devem
rejeitar. O CYK pode ter S0 em T[1,4], mas não em T[1,5]. Mostrar “24/24 casos
especificados passaram” e mencionar os testes automatizados. Comparar:

| Método | Decisão | Limitação |
| --- | --- | --- |
| Preditivo | Escolhe pelo próximo token | Exige gramática LL(1) |
| Backtracking | Tenta e restaura posições | Pode repetir muito trabalho |
| CYK | Combina trechos já reconhecidos | Exige FNC e tem custo cúbico |

### Código que deve mostrar e explicar

Abrir `minic/cyk.py`, função `recognize`. Apontar o caso vazio, a base de um
token, os laços `length`, `i` e `k`, a busca por regras binárias, a atualização
da célula e `accepted = start in table[0, n]`. As células internas usam [i,j);
a saída usa T[i,j] inclusiva, com posições começando em 1. As testemunhas
registram a produção e as células filhas usadas para explicar a combinação.

### Demonstração

```powershell
python main.py analisar --codigo "x = 1;" --metodo cyk --tabela --celula 1:4
python main.py analisar --codigo "x = 1; )" --tabela
python main.py testar
```

No segundo comando todos os métodos são executados. Explicar os três
resultados: o preditivo encontra token inesperado; o backtracking esgota as
alternativas; o CYK não deriva o trecho completo. Para os cenários adicionais
de vazio e um token, deixar preparados:

```powershell
python main.py analisar --arquivo exemplos/vazia.mc --metodo cyk --tabela
python main.py analisar --codigo ";" --metodo cyk --tabela
```

A lauda não enumera o que chama de “quatro casos” CYK. A preparação abrange
vazio, um token, não vazia aceita e não vazia rejeitada, além dos passos da tabela;
confirmem a classificação usada em aula com o professor.

## Preparação conjunta

Cada pessoa deve ensaiar a sequência slide -> trecho do código -> comando ->
explicação do resultado. Slides devem ter poucas frases, uma regra ou um
diagrama e recortes legíveis; os arquivos completos ficam no editor. Incluam
as referências da teoria no rodapé dos slides pertinentes (FONTES.md contém
os links). A assistência de IA está declarada no relatório; cada integrante
deve relatar sua revisão e participação efetivas.

Não usar quatro entradas válidas diferentes para a demonstração obrigatória:
os três reconhecedores devem executar a mesma `x = 1;`. A entrada inválida
comum é `x = 1; )`. As adaptações da gramática e a aceitação da cadeia inteira
devem aparecer nas explicações. A equipe de quatro pessoas não precisa de TDS.
