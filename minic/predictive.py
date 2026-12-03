"""Recursivo preditivo: uma função explícita para cada não terminal.

Cada função escolhe pela tabela LL(1) e chama funções/consome terminais.
FIRST/FOLLOW são calculados pela equipe em grammar.py (base teórica: Cornell).
"""
from .grammar import ll1_data
from .common import Trace, diagnostic
import sys


class SyntaxFailure(Exception):
    pass


class Predictive:
    def __init__(self, tokens, capture_stack=False):
        self.tokens, self.pos, self.trace = tokens, 0, Trace()
        self.table = ll1_data()[2]
        self.capture_stack = capture_stack

    def record(self, action, **details):
        if self.capture_stack:
            # Fotografia das chamadas reais; não é uma pilha usada para reconhecer.
            stack = []
            frame = sys._getframe(1)
            try:
                while frame is not None:
                    name = frame.f_code.co_name
                    if frame.f_locals.get('self') is self and name not in ('choose', 'eat'):
                        stack.append(name + '()')
                    frame = frame.f_back
            finally:
                del frame
            details['stack'] = list(reversed(stack))
        self.trace.add(action, **details)

    def lookahead(self):
        return self.tokens[self.pos].type if self.pos < len(self.tokens) else 'EOF'

    def choose(self, name):
        self.record('chamada', function=name, position=self.pos, lookahead=self.lookahead())
        key = name, self.lookahead()
        if key not in self.table:
            expected = {t for a, t in self.table if a == name}
            raise SyntaxFailure(diagnostic(self.tokens, self.pos, expected))
        body = self.table[key]
        self.record('producao', nonterminal=name, body=list(body), position=self.pos)
        return body

    def eat(self, kind):
        if self.lookahead() != kind:
            raise SyntaxFailure(diagnostic(self.tokens, self.pos, {kind}))
        self.record('consumo', token=kind, lexeme=self.tokens[self.pos].lexeme, position=self.pos)
        self.pos += 1

    def programa(self):
        self.choose('Programa'); self.lista()

    def lista(self):
        if self.choose('Lista'):
            self.comando(); self.lista()

    def comando(self):
        body = self.choose('Comando')
        if body[0] == 'ID':
            self.eat('ID'); self.depois_id()
        elif body[0] == 'IF':
            self.eat('IF'); self.eat('LP'); self.cond(); self.eat('RP'); self.bloco(); self.senao()
        elif body[0] == 'WHILE':
            self.eat('WHILE'); self.eat('LP'); self.cond(); self.eat('RP'); self.bloco()
        elif body[0] == 'FOR':
            self.eat('FOR'); self.eat('LP'); self.inicio(); self.eat('SEMI')
            self.condicao(); self.eat('SEMI'); self.passo(); self.eat('RP'); self.bloco()
        elif body[0] == 'Declaracao':
            self.declaracao(); self.eat('SEMI')
        else:
            self.bloco()

    def depois_id(self):
        body = self.choose('DepoisID')
        if body[0] == 'LP':
            self.eat('LP'); self.args(); self.eat('RP'); self.eat('SEMI')
        elif body[0] == 'ASSIGN':
            self.eat('ASSIGN'); self.expr(); self.eat('SEMI')
        else:
            self.eat(body[0]); self.eat('SEMI')

    def declaracao(self):
        self.choose('Declaracao'); self.tipo(); self.eat('ID'); self.inicializador(); self.declaradores()

    def tipo(self):
        self.eat(self.choose('Tipo')[0])

    def inicializador(self):
        if self.choose('Inicializador'):
            self.eat('ASSIGN'); self.expr()

    def declaradores(self):
        if self.choose('Declaradores'):
            self.eat('COMMA'); self.eat('ID'); self.inicializador(); self.declaradores()

    def inicio(self):
        body = self.choose('Inicio')
        if body:
            if body[0] == 'Declaracao':
                self.declaracao()
            else:
                self.atualizacao()

    def condicao(self):
        if self.choose('Condicao'):
            self.cond()

    def passo(self):
        if self.choose('Passo'):
            self.atualizacao()

    def atualizacao(self):
        self.choose('Atualizacao'); self.eat('ID'); self.sufixo()

    def sufixo(self):
        body = self.choose('Sufixo')
        self.eat(body[0])
        if body[0] == 'ASSIGN':
            self.expr()

    def bloco(self):
        self.choose('Bloco'); self.eat('LB'); self.lista(); self.eat('RB')

    def senao(self):
        if self.choose('Senao'):
            self.eat('ELSE'); self.bloco()

    def cond(self):
        self.choose('Cond'); self.expr(); self.rel(); self.expr()

    def rel(self):
        self.eat(self.choose('Rel')[0])

    def expr(self):
        self.choose('Expr'); self.termo(); self.mais_expr()

    def mais_expr(self):
        body = self.choose('MaisExpr')
        if body:
            self.eat(body[0]); self.termo(); self.mais_expr()

    def termo(self):
        self.choose('Termo'); self.fator(); self.mais_termo()

    def mais_termo(self):
        body = self.choose('MaisTermo')
        if body:
            self.eat(body[0]); self.fator(); self.mais_termo()

    def fator(self):
        body = self.choose('Fator')
        if body[0] == 'LP':
            self.eat('LP'); self.expr(); self.eat('RP')
        elif body[0] in ('PLUS', 'MINUS'):
            self.eat(body[0]); self.fator()
        else:
            self.eat(body[0])

    def args(self):
        if self.choose('Args'):
            self.expr(); self.mais_args()

    def mais_args(self):
        if self.choose('MaisArgs'):
            self.eat('COMMA'); self.expr(); self.mais_args()

    def run(self):
        try:
            self.programa()
            if self.lookahead() != 'EOF':
                raise SyntaxFailure(diagnostic(self.tokens, self.pos, {'EOF'}))
            self.record('aceitacao', position=self.pos)
            return self.trace.result('preditivo', True, 'Toda a cadeia foi reconhecida.', consumed=self.pos)
        except SyntaxFailure as error:
            self.record('rejeicao', position=self.pos, reason=str(error))
            return self.trace.result('preditivo', False, str(error), consumed=self.pos)
