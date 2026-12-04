from contextlib import redirect_stderr, redirect_stdout
import csv
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from main import main
from minic.grammar import ll1_data
from minic.service import analyze


class PredictiveDisplayTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.csv_path = Path(self.directory.name) / 'saida' / 'tabela_ll1.csv'
        default_path = patch('main.DEFAULT_LL1_CSV', self.csv_path)
        default_path.start()
        self.addCleanup(default_path.stop)

    def read_csv(self, path=None):
        with (path or self.csv_path).open(encoding='utf-8-sig', newline='') as stream:
            return list(csv.DictReader(stream, delimiter=';'))

    def run_cli(self, source, *options):
        output = StringIO()
        with redirect_stdout(output):
            status = main(['analisar', '--codigo', source, *options])
        return status, output.getvalue()

    def test_table_defaults_to_predictive_and_always_exports_complete_matrix(self):
        status, output = self.run_cli('x=1;', '--tabela-preditiva')
        self.assertEqual(status, 0)
        rows = {row['Não terminal']: row for row in self.read_csv()}
        self.assertEqual(rows['DepoisID']['ASSIGN'], 'ASSIGN Expr SEMI*')
        self.assertEqual(rows['MaisExpr']['SEMI'], 'eps*')
        self.assertEqual(rows['DepoisID']['LP'], 'LP Args RP SEMI')
        self.assertEqual(rows['Tipo']['FLOAT'], 'FLOAT')
        self.assertIn(str(self.csv_path.resolve()), output)
        self.assertNotIn('ASSIGN Expr SEMI', output)
        self.assertNotIn('| Não terminal', output)
        self.assertNotIn('BACKTRACKING:', output)
        self.assertNotIn('CYK:', output)

    def test_complete_table_contains_every_filled_cell(self):
        status, output = self.run_cli('x();', '--tabela-preditiva', 'completa')
        self.assertEqual(status, 0)
        rows = {row['Não terminal']: row for row in self.read_csv()}
        for (name, token), body in ll1_data()[2].items():
            self.assertEqual(rows[name][token].removesuffix('*'), ' '.join(body) or 'eps')
        self.assertEqual(rows['Comando']['ASSIGN'], '-')

    def test_custom_csv_path_defaults_to_complete_and_uses_excel_encoding(self):
        path = Path(self.directory.name) / 'outra pasta' / 'minha tabela.csv'
        status, output = self.run_cli('float x=1.5;', '--csv', str(path))
        self.assertEqual(status, 0)
        self.assertTrue(path.read_bytes().startswith(b'\xef\xbb\xbf'))
        rows = {row['Não terminal']: row for row in self.read_csv(path)}
        self.assertEqual(rows['Tipo']['FLOAT'], 'FLOAT*')
        self.assertEqual(rows['Sufixo']['INC'], 'INC')
        self.assertNotIn('BACKTRACKING:', output)
        self.assertNotIn('CYK:', output)
        self.assertFalse(self.csv_path.exists())

    def test_csv_path_and_table_flag_always_export_complete_matrix(self):
        path = Path(self.directory.name) / 'completa.csv'
        status, output = self.run_cli('x=1;', '--tabela-preditiva', '--csv', str(path))
        self.assertEqual(status, 0)
        rows = {row['Não terminal']: row for row in self.read_csv(path)}
        self.assertEqual(rows['Tipo']['INT'], 'INT')
        self.assertEqual(rows['DepoisID']['LP'], 'LP Args RP SEMI')
        self.assertEqual(rows['DepoisID']['ASSIGN'], 'ASSIGN Expr SEMI*')

    def test_csv_write_failure_reports_an_actionable_error(self):
        error_output = StringIO()
        with patch('main.export_predictive_table', side_effect=PermissionError('arquivo em uso')):
            with redirect_stderr(error_output), self.assertRaises(SystemExit) as error:
                self.run_cli('x=1;', '--csv', str(self.csv_path))
        self.assertEqual(error.exception.code, 2)
        self.assertIn('Não foi possível salvar o CSV LL(1)', error_output.getvalue())

    def test_csv_does_not_accept_an_unrelated_method(self):
        error_output = StringIO()
        with redirect_stderr(error_output), self.assertRaises(SystemExit) as error:
            self.run_cli('x=1;', '--metodo', 'cyk', '--csv', str(self.csv_path))
        self.assertEqual(error.exception.code, 2)
        self.assertFalse(self.csv_path.exists())

    def test_stack_captures_real_nested_calls_and_finishes_at_run(self):
        result = analyze('x=1;', ('preditivo',), capture_stack=True)['results'][0]
        factor = next(e for e in result['events']
                      if e['action'] == 'chamada' and e['function'] == 'Fator')
        self.assertEqual(factor['stack'], ['run()', 'programa()', 'lista()', 'comando()',
                                          'depois_id()', 'expr()', 'termo()', 'fator()'])
        self.assertEqual(result['events'][-1]['stack'], ['run()'])
        status, output = self.run_cli('x=1;', '--pilha')
        self.assertEqual(status, 0)
        self.assertIn('expr() -> termo() -> fator()', ' '.join(output.split()))
        self.assertIn('próximo: NUM', output)

    def test_display_preserves_rejection_and_reports_missing_cell(self):
        for source in ('x=;', 'x=1', 'x=1; )'):
            with self.subTest(source=source):
                status, output = self.run_cli(source, '--tabela-preditiva', '--pilha')
                self.assertEqual(status, 1)
                self.assertIn('PREDITIVO: REJEITA', output)
                self.assertTrue(any('ERRO*' in row.values() for row in self.read_csv()))
                self.assertIn('REJEICAO', output)

    def test_stack_merges_all_events_without_duplicate_steps(self):
        status, output = self.run_cli('x=2;', '--pilha', '--passos')
        self.assertEqual(status, 0)
        self.assertIn('PRODUÇÃO -> DepoisID -> ASSIGN Expr SEMI', output)
        self.assertIn("CONSUMO -> NUM '2' -> avança para posição 3", output)
        self.assertIn('PRODUÇÃO -> MaisExpr -> eps', output)
        lines = [line for line in output.splitlines() if line[:4].isdigit()]
        self.assertEqual([int(line[:4]) for line in lines], list(range(1, 26)))
        self.assertNotIn('body=[', output)

    def test_stack_alone_includes_consumption_and_rejection_reason(self):
        status, output = self.run_cli('x=;', '--pilha')
        self.assertEqual(status, 1)
        self.assertIn("CONSUMO -> ID 'x'", output)
        self.assertIn('REJEICAO -> Erro sintático', output)

    def test_default_trace_and_lexical_errors(self):
        result = analyze('x=1;', ('preditivo',))['results'][0]
        self.assertTrue(all('stack' not in event for event in result['events']))
        status, output = self.run_cli('x=@;', '--tabela-preditiva', '--pilha')
        self.assertEqual(status, 2)
        self.assertIn('ERRO LÉXICO', output)
        self.assertNotIn('PILHA DE CHAMADAS', output)
        self.assertFalse(self.csv_path.exists())


if __name__ == '__main__':
    unittest.main()
