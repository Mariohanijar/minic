from contextlib import redirect_stdout
from io import StringIO
import unittest

from main import main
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
        self.assertIn('DepoisID -> ASSIGN Expr SEMI', output)
        self.assertIn('MaisExpr -> eps', output)
        self.assertNotIn('DepoisID -> LP Args RP SEMI', output)
        self.assertNotIn('BACKTRACKING:', output)
        self.assertNotIn('CYK:', output)

    def test_complete_table_contains_every_filled_cell(self):
        status, output = self.run_cli('x();', '--tabela-preditiva', 'completa')
        self.assertEqual(status, 0)
        for (name, token), body in ll1_data()[2].items():
            row = f'{name:<15} | {token:<14} | {name} -> {" ".join(body) or "eps"}'
            self.assertIn(row, output)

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
                self.assertIn('ERRO: célula vazia', output)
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
