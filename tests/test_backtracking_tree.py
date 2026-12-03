from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from main import main
from minic.backtracking import Backtracking
from minic.lexer import tokenize
from minic.search_tree import render_search_tree
from minic.service import analyze


class BacktrackingTreeTests(unittest.TestCase):
    def result(self, source, **options):
        return analyze(source, ('backtracking',), capture_tree=True, **options)['results'][0]

    def run_cli(self, source, *options):
        output = StringIO()
        with redirect_stdout(output):
            status = main(['analisar', '--codigo', source, '--arvore', *options])
        return status, output.getvalue()

    def test_only_complete_selected_path_has_accepted_tokens(self):
        result = self.result('x=2;')
        nodes = result['search_tree']['nodes']
        selected = [n['label'] for n in nodes if n['kind'] == 'token' and n['status'] == 'aceito']
        self.assertEqual(selected, ["ID 'x' (token 0)", "ASSIGN '=' (token 1)",
                                    "NUM '2' (token 2)", "SEMI ';' (token 3)"])
        self.assertTrue(any(n['label'] == 'Comando → ID LP Args RP SEMI'
                            and n['status'] == 'cortado' for n in nodes))
        self.assertTrue(any(n['kind'] == 'falha' and 'ASSIGN' in n['label'] for n in nodes))
        self.assertTrue(all(n['status'] != 'explorando' for n in nodes))
        for n in nodes:
            if n['parent'] is not None:
                self.assertLess(n['parent'], n['id'])
                if n['status'] == 'aceito':
                    self.assertEqual(nodes[n['parent']]['status'], 'aceito')

    def test_capture_and_node_limit_do_not_change_recognition_or_trace(self):
        for source in ('x=2;', 'x=2', 'if(x<1){}else{}', '', 'x=2;)'):
            with self.subTest(source=source):
                baseline = analyze(source, ('backtracking',))['results'][0]
                for limit in (1, 8, 600):
                    shown = self.result(source, max_tree_nodes=limit)
                    self.assertEqual({k: v for k, v in shown.items() if k != 'search_tree'}, baseline)
                    self.assertLessEqual(len(shown['search_tree']['nodes']), limit)
        self.assertNotIn('search_tree', baseline)
        self.assertTrue(self.result('x=2;', max_tree_nodes=1)['search_tree']['truncated'])

    def test_locally_successful_alternative_is_cut_after_continuation_failure(self):
        grammar = {'S0': [('A', 'NUM')], 'A': [('ID',), ('ID', 'LP', 'RP')]}
        result = Backtracking(tokenize('x() 2'), grammar, start='S0', capture_tree=True).run()
        nodes = result['search_tree']['nodes']
        self.assertTrue(result['accepted'])
        self.assertTrue(any(n['label'] == 'A → ID' and n['status'] == 'cortado' for n in nodes))
        self.assertTrue(any(n['label'] == 'A → ID LP RP' and n['status'] == 'aceito' for n in nodes))

    def test_rejection_has_no_accepted_nodes_and_explains_eof(self):
        result = self.result('x=2')
        self.assertFalse(result['accepted'])
        nodes = result['search_tree']['nodes']
        self.assertFalse(any(n['status'] in ('aceito', 'explorando') for n in nodes))
        self.assertTrue(any('Esperado SEMI, encontrado EOF' == n['label'] for n in nodes))

    def test_empty_input_includes_accepted_epsilon(self):
        result = self.result('')
        self.assertTrue(result['accepted'])
        self.assertTrue(any(n['kind'] == 'epsilon' and n['status'] == 'aceito'
                            for n in result['search_tree']['nodes']))

    def test_resource_limit_marks_open_branch_inconclusive(self):
        result = Backtracking(tokenize('x=2;'), max_attempts=1, capture_tree=True).run()
        self.assertIsNone(result['accepted'])
        nodes = result['search_tree']['nodes']
        self.assertTrue(any(n['status'] == 'inconclusivo' for n in nodes))
        self.assertFalse(any(n['status'] in ('aceito', 'explorando') for n in nodes))

    def test_cli_defaults_to_backtracking_and_uses_visible_cuts_without_color(self):
        status, output = self.run_cli('x=2;', '--sem-cor')
        self.assertEqual(status, 0)
        self.assertIn('BACKTRACKING: ACEITA', output)
        self.assertIn('├──', output)
        self.assertIn('[X CORTADO]', output)
        self.assertNotIn('\033[', output)
        self.assertNotIn('PREDITIVO:', output)
        self.assertNotIn('CYK:', output)
        colored = render_search_tree(self.result('x=2;')['search_tree'], color=True)
        self.assertIn('\033[31;9m', colored)

    def test_cli_truncation_and_json_export(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'tree.json'
            status, output = self.run_cli('x=2;', '--limite-nos', '5', '--json', str(path))
            self.assertEqual(status, 0)
            self.assertIn('EXIBIÇÃO PARCIAL', output)
            result = json.loads(path.read_text(encoding='utf-8'))['results'][0]
            self.assertTrue(result['accepted'])
            self.assertEqual(len(result['search_tree']['nodes']), 5)

    def test_cli_invalid_options_and_lexical_error(self):
        for options in (('--metodo', 'preditivo'), ('--limite-nos', '0'), ('--pilha',)):
            with self.subTest(options=options), redirect_stderr(StringIO()):
                with self.assertRaises(SystemExit) as error:
                    self.run_cli('x=2;', *options)
                self.assertEqual(error.exception.code, 2)
        status, output = self.run_cli('x=@;')
        self.assertEqual(status, 2)
        self.assertNotIn('ÁRVORE', output)

    def test_cli_can_combine_all_methods_and_predictive_stack(self):
        status, output = self.run_cli('x=2;', '--metodo', 'todos', '--pilha')
        self.assertEqual(status, 0)
        for label in ('BACKTRACKING: ACEITA', 'PREDITIVO: ACEITA', 'CYK: ACEITA', 'PILHA DE CHAMADAS'):
            self.assertIn(label, output)


if __name__ == '__main__':
    unittest.main()
