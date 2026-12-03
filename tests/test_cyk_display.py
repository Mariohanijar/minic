import contextlib
import io
import re
import unittest
from main import print_analysis
from minic.cyk_display import render_cyk_blocks
from minic.service import analyze


class CYKDisplayTests(unittest.TestCase):
    def test_triangle_contains_every_cell_and_base_tokens(self):
        data = analyze('x = 1;', ('cyk',))
        result = data['results'][0]
        text = render_cyk_blocks(result, data['tokens'], width=100)
        positions = re.findall(r'T\[(\d+),(\d+)\]', text)
        self.assertEqual(len(positions), 10)
        self.assertEqual(positions[0], ('1', '4'))
        self.assertEqual(positions[-4:], [('1','1'), ('2','2'), ('3','3'), ('4','4')])
        for cell in result['table']:
            for symbol in cell['symbols']:
                self.assertIn(symbol, text)
        self.assertIn('∅', text)
        footer = text.rstrip().splitlines()[-2:]
        self.assertIn('ASSIGN', footer[0])
        self.assertIn('x', footer[1])
        self.assertTrue(all(len(line) <= 100 for line in text.splitlines()))

    def test_narrow_terminal_does_not_omit_cells(self):
        data = analyze('mostrar(123);', ('cyk',))
        text = render_cyk_blocks(data['results'][0], data['tokens'], width=42)
        positions = re.findall(r'T\[(\d+),(\d+)\]', text)
        n = len(data['tokens'])
        self.assertEqual(len(positions), n*(n+1)//2)
        self.assertEqual(len(set(positions)), len(positions))
        self.assertIn('continuação horizontal', text)
        block_lines = [line for line in text.splitlines() if line.startswith(('+', '|'))]
        self.assertTrue(all(len(line) <= 42 for line in block_lines))

    def test_empty_and_single_token(self):
        for code in ('', ';'):
            data = analyze(code, ('cyk',))
            text = render_cyk_blocks(data['results'][0], data['tokens'])
            self.assertIn('sem tabela' if not code else 'T[1,1]', text)

    def test_cell_explanation_is_preserved_with_blocks(self):
        data = analyze('x=1;', ('cyk',))
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            print_analysis(data, table=True, cell=(1,4))
        text = stream.getvalue()
        self.assertRegex(text, r'\+-{12,}\+')
        self.assertIn('EXPLICAÇÃO DE T[1,4]', text)
        self.assertIn('S0 -> TOK_ID', text)
        self.assertIn('divisão k=1', text)


if __name__ == '__main__':
    unittest.main()
