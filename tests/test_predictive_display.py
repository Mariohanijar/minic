from contextlib import redirect_stdout
from io import StringIO
import os
import unittest
from unittest.mock import patch

from main import main, print_terminal_matrix
from minic.grammar import ll1_data
from minic.service import analyze


class PredictiveDisplayTests(unittest.TestCase):
    def run_cli(self, source, *options):
        output = StringIO()
        with redirect_stdout(output):
            status = main(['analisar', '--codigo', source, *options])
        return status, output.getvalue()

    def test_table_defaults_to_predictive_and_shows_used_cells(self):
        status, output = self.run_cli('x=1;', '--tabela-preditiva')
        self.assertEqual(status, 0)
        self.assertIn('ASSIGN Expr SEMI*', output)
        self.assertIn('MaisExpr', output)
        self.assertIn('eps*', output)
        self.assertNotIn('LP Args RP SEMI', output)
        self.assertIn('| Não terminal', output)
        self.assertIn('| ID', output)
        self.assertIn('| ASSIGN', output)
        self.assertNotIn('BACKTRACKING:', output)
        self.assertNotIn('CYK:', output)

    def test_complete_table_contains_every_filled_cell(self):
        with patch('main.print_terminal_matrix') as matrix:
            status, output = self.run_cli('x();', '--tabela-preditiva', 'completa')
        self.assertEqual(status, 0)
        names, columns, cells = matrix.call_args.args
        for (name, token), body in ll1_data()[2].items():
            self.assertIn(name, names)
            self.assertIn(token, columns)
            self.assertEqual(cells[name, token].removesuffix('*'), ' '.join(body) or 'eps')
        self.assertEqual(cells['Comando', 'ASSIGN'], '-')

    def test_matrix_splits_columns_and_wraps_without_exceeding_terminal(self):
        names, columns = ['Comando', 'DepoisID'], ['ID', 'ASSIGN', 'LP']
        cells = {('Comando', 'ID'): 'ID DepoisID*', ('Comando', 'ASSIGN'): '-',
                 ('Comando', 'LP'): '-', ('DepoisID', 'ID'): '-',
                 ('DepoisID', 'ASSIGN'): 'ASSIGN Expr SEMI*',
                 ('DepoisID', 'LP'): 'LP Args RP SEMI'}
        output = StringIO()
        with patch('main.shutil.get_terminal_size', return_value=os.terminal_size((45, 24))):
            with redirect_stdout(output):
                print_terminal_matrix(names, columns, cells)
        text = output.getvalue()
        self.assertIn('Bloco de colunas', text)
        for line in text.splitlines():
            self.assertLessEqual(len(line), 45)
        for token in ('ID DepoisID*', 'ASSIGN Expr SEMI*', 'LP Args RP SEMI'):
            self.assertIn(token, text)

    def test_stack_captures_real_nested_calls_and_finishes_at_run(self):
        result = analyze('x=1;', ('preditivo',), capture_stack=True)['results'][0]
        factor = next(e for e in result['events']
                      if e['action'] == 'chamada' and e['function'] == 'Fator')
        self.assertEqual(factor['stack'], ['run()', 'programa()', 'lista()', 'comando()',
                                          'depois_id()', 'expr()', 'termo()', 'fator()'])
        self.assertEqual(result['events'][-1]['stack'], ['run()'])
        status, output = self.run_cli('x=1;', '--pilha')
        self.assertEqual(status, 0)
        self.assertIn('expr() -> termo() -> fator()', output)
        self.assertIn('próximo: NUM', output)

    def test_display_preserves_rejection_and_reports_missing_cell(self):
        for source in ('x=;', 'x=1', 'x=1; )'):
            with self.subTest(source=source):
                status, output = self.run_cli(source, '--tabela-preditiva', '--pilha')
                self.assertEqual(status, 1)
                self.assertIn('PREDITIVO: REJEITA', output)
                self.assertIn('ERRO*', output)
                self.assertIn('REJEICAO', output)

    def test_default_trace_and_lexical_errors(self):
        result = analyze('x=1;', ('preditivo',))['results'][0]
        self.assertTrue(all('stack' not in event for event in result['events']))
        status, output = self.run_cli('x=@;', '--tabela-preditiva', '--pilha')
        self.assertEqual(status, 2)
        self.assertIn('ERRO LÉXICO', output)
        self.assertNotIn('PILHA DE CHAMADAS', output)


if __name__ == '__main__':
    unittest.main()
