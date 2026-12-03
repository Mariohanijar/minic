import itertools
import json
from pathlib import Path
import random
import unittest
from minic.service import analyze
from minic.lexer import tokenize
from minic.backtracking import Backtracking
from minic.cnf import convert, language_cnf, validate
from minic.cyk import recognize
from minic.grammar import PREDICTIVE, ll1_data


class RecognitionTests(unittest.TestCase):
    def test_expected_corpus(self):
        cases = json.loads((Path(__file__).parents[1] / 'testes/casos.json').read_text(encoding='utf-8'))
        for case in cases:
            with self.subTest(case=case['id']):
                data = analyze(case['source'])
                if case.get('expected_lexical'):
                    self.assertIn('lexical_error', data)
                    self.assertEqual(data['results'], [])
                else:
                    self.assertEqual(len(data['results']), 3)
                    self.assertTrue(data['agreement'])
                    for result in data['results']:
                        self.assertIs(result['accepted'], case['expected'])

    def test_predictive_function_for_each_nonterminal(self):
        from minic.predictive import Predictive
        names = {'DepoisID':'depois_id','MaisExpr':'mais_expr','MaisTermo':'mais_termo','MaisArgs':'mais_args'}
        for a in PREDICTIVE:
            self.assertTrue(callable(getattr(Predictive, names.get(a, a.lower()))))
        self.assertTrue(ll1_data()[2])  # Construção também verifica conflitos.

    def test_backtracking_resumes_after_later_failure(self):
        # A primeira alternativa de A termina com sucesso; S0 falha depois.
        grammar = {'S0': [('A', 'NUM')], 'A': [('ID',), ('ID', 'LP', 'RP')]}
        result = Backtracking(tokenize('x() 2'), grammar, start='S0').run()
        self.assertTrue(result['accepted'])
        events = result['events']
        success = next(i for i,e in enumerate(events) if e['action']=='sucesso_local' and e.get('nonterminal')=='A')
        failure = next(i for i,e in enumerate(events) if i > success and e['action']=='falha' and e['expected']=='NUM')
        retry = next(i for i,e in enumerate(events) if i > failure and e['action']=='tentativa' and e.get('body')==['ID','LP','RP'])
        self.assertLess(success, failure); self.assertLess(failure, retry)

    def test_if_else_reopens_completed_command(self):
        result = analyze('if(x<1){}else{}', ('backtracking',))['results'][0]
        self.assertTrue(result['accepted'])
        self.assertGreater(result['event_counts'].get('retomar_escolhas', 0), 0)

    def test_cnf_and_nullable_repeated_positions(self):
        validate(language_cnf()[0])
        grammar = {'Programa': [('A','A')], 'A': [('ID',), ()]}
        cnf, _ = convert(grammar)
        for s in ('', 'x', 'x x'):
            self.assertTrue(recognize(tokenize(s), cnf)['accepted'])
        self.assertFalse(recognize(tokenize('x x x'), cnf)['accepted'])

    def test_cyk_base_empty_reject_combine(self):
        for code, accepted in [('', True), (';', False), ('x=1;', True), ('x=;', False)]:
            r = analyze(code, ('cyk',))['results'][0]
            self.assertIs(r['accepted'], accepted)
            n = len(tokenize(code))
            self.assertEqual(len(r['table']), n*(n+1)//2)
            self.assertEqual(r['splits'], n*(n-1)*(n+1)//6)

    def test_lexical_longest_operator_and_positions(self):
        ts = tokenize('// oi\nx <= 2;')
        self.assertEqual([t.type for t in ts], ['ID','LE','NUM','SEMI'])
        self.assertEqual((ts[0].line, ts[0].column), (2,1))
        self.assertEqual(tokenize('ifx')[0].type, 'ID')

    def test_exhaustive_short_token_sequences(self):
        # Oráculo independente: neste alfabeto e até 4 tokens só eps e
        # ID ASSIGN (ID|NUM) SEMI são programas válidos.
        alphabet = ['ID','ASSIGN','NUM','SEMI','RP']
        for n in range(5):
            for seq in itertools.product(alphabet, repeat=n):
                expected = not seq or (n == 4 and seq[0]=='ID' and seq[1]=='ASSIGN' and seq[2] in ('ID','NUM') and seq[3]=='SEMI')
                data = analyze(token_types=seq)
                for r in data['results']:
                    self.assertIs(r['accepted'], bool(expected), (seq,r['method']))

    def test_generated_valid_programs_and_extra_token(self):
        rng = random.Random(2026)
        def expr(depth=0):
            if depth > 1 or rng.random()<.5:
                return rng.choice(['x','1','23'])
            return '('+expr(depth+1)+rng.choice(['+','-','*','/'])+expr(depth+1)+')'
        for _ in range(35):
            source = rng.choice([f'x={expr()};', f'f({expr()}, {expr()});', f'if(x<2){{x={expr()};}}else{{}}'])
            self.assertTrue(all(r['accepted'] for r in analyze(source)['results']), source)
            self.assertTrue(all(r['accepted'] is False for r in analyze(source+' )')['results']), source)

    def test_limits_are_inconclusive(self):
        r = Backtracking(tokenize('x=1;'), max_attempts=1).run()
        self.assertIsNone(r['accepted'])
        self.assertEqual(r['status'], 'limite')
        self.assertIn('limit', analyze('x=1;'*25))


if __name__ == '__main__':
    unittest.main()
