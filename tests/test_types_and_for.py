from contextlib import redirect_stdout
import csv
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from main import main
from minic.cnf import language_cnf, validate
from minic.grammar import ll1_data
from minic.lexer import tokenize
from minic.service import analyze


class TypesAndForTests(unittest.TestCase):
    def assert_recognition(self, source, expected):
        data = analyze(source)
        self.assertNotIn('lexical_error', data)
        self.assertNotIn('limit', data)
        self.assertTrue(data['agreement'])
        self.assertEqual(len(data['results']), 3)
        for result in data['results']:
            self.assertIs(result['accepted'], expected, (source, result['method'], result['message']))

    def test_type_and_for_keywords_and_numeric_positions(self):
        tokens = tokenize('int x = 1;\nfloat y = .5e+2; for(intx=0;intx<3;intx++){}')
        self.assertEqual([t.type for t in tokens[:10]],
                         ['INT', 'ID', 'ASSIGN', 'NUM', 'SEMI', 'FLOAT', 'ID', 'ASSIGN', 'NUM', 'SEMI'])
        self.assertEqual((tokens[8].lexeme, tokens[8].line, tokens[8].column), ('.5e+2', 2, 11))
        self.assertEqual([t.type for t in tokens[10:14]], ['FOR', 'LP', 'ID', 'ASSIGN'])
        self.assertEqual([t.type for t in tokenize('forx floatx intx x++ x-- x+1 x-1')],
                         ['ID', 'ID', 'ID', 'ID', 'INC', 'ID', 'DEC', 'ID', 'PLUS', 'NUM', 'ID', 'MINUS', 'NUM'])

    def test_declarations_and_real_expressions(self):
        for source in (
            'int x;', 'float y;', 'int x = 1;', 'float y = 1.5;',
            'int x, y = 2, z;', 'float a = .5, b = 1., c = 2e-3;',
            'float x = -1.5 + +2 * (3.0 / .5);', 'x = 1.5;',
            'int i = 0; i++; i--;', '{ float x; int i = -1; }',
            'float x = 1.5; if (x < 2.0) { x = x + .1; } else { x--; }',
            'int i = 0; while (i < 2) { i++; }',
        ):
            with self.subTest(source=source):
                self.assert_recognition(source, True)

    def test_for_initialization_condition_and_update(self):
        for source in (
            'for (int i = 0; i < 3; i++) {}',
            'for (i = 0; i <= 3; i = i + 1) { mostrar(i); }',
            'for (int i = 3; i > 0; i--) { x = x + i; }',
            'for (float f = .5; f < 1.; f = f + 1e-2) {}',
            'for (;;) {}', 'for (; i < 3;) {}', 'for (i = 3;; i--) {}',
            'for (int i = 0, j = 1; i < 3; i++) { j = j + i; }',
            'for (int i = 0; i < 2; i++) { for (int j = 0; j < 2; j++) {} }',
            'for (int i=0;i<2;i++) { if(i==1) {} else { while(i<0) {} } }',
        ):
            with self.subTest(source=source):
                self.assert_recognition(source, True)

    def test_invalid_declarations_and_for_headers(self):
        for source in (
            'int;', 'float = 1.5;', 'int 1 = 2;', 'int x = ;', 'float x',
            'int x,;', 'float x = 1.5,;', 'int int;', 'for = 1;',
            'for (int i = 0 i < 3; i++) {}', 'for (int i = 0; i < 3 i++) {}',
            'for (int i = 0; i < 3; i++;) {}', 'for (int i = 0; i < 3; i++) x++;',
            'for (int i = 0; i < 3; i++ {}', 'for (int i = 0; i < 3; i++) {',
            'for (int i = ; i < 3; i++) {}', 'for (int i = 0; i; i++) {}',
            'for (int i = 0; i < 3; float j = 1.0) {}',
            'for (int i = 0; i < 3; 1++) {}', 'for () {}', 'for (;;) {} )',
            'x = -;', 'x = 1.2.3;', 'x = 1e;',
        ):
            with self.subTest(source=source):
                self.assert_recognition(source, False)

    def test_extra_tokens_after_new_valid_constructs_are_rejected(self):
        for source in ('int x;', 'float x=1.5;', 'for(int i=0;i<3;i++){}'):
            with self.subTest(source=source):
                self.assert_recognition(source + ' )', False)

    def test_extended_grammars_remain_ll1_and_cnf(self):
        table = ll1_data()[2]
        self.assertEqual(table['Tipo', 'INT'], ('INT',))
        self.assertEqual(table['Tipo', 'FLOAT'], ('FLOAT',))
        self.assertEqual(table['Inicio', 'SEMI'], ())
        self.assertEqual(table['Condicao', 'SEMI'], ())
        self.assertEqual(table['Passo', 'RP'], ())
        self.assertEqual(table['Sufixo', 'INC'], ('INC',))
        validate(language_cnf()[0])

    def test_new_constructs_support_terminal_table_and_stack(self):
        output = StringIO()
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'tabela.csv'
            with redirect_stdout(output):
                status = main(['analisar', '--codigo', 'for(int i=0;i<3;i++) { float x=1.5; }',
                               '--tabela-preditiva', '--pilha', '--csv', str(path)])
            with path.open(encoding='utf-8-sig', newline='') as stream:
                rows = {row['Não terminal']: row for row in csv.DictReader(stream, delimiter=';')}
        self.assertEqual(status, 0)
        text = output.getvalue()
        self.assertIn('PREDITIVO: ACEITA', text)
        self.assertEqual(rows['Comando']['FOR'], 'FOR LP Inicio SEMI Condicao SEMI Passo RP Bloco*')
        self.assertEqual(rows['Tipo']['FLOAT'], 'FLOAT*')
        self.assertIn('declaracao() -> tipo()', text)


if __name__ == '__main__':
    unittest.main()
