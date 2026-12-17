"""python -m unittest discover tests   - parser regression tests (expected line ranges for every language sample)"""
import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import codemap, codemap_langs, gen_synthetic

S = os.path.join(HERE, 'samples')
EXPECT = {   # file: {name: (start, end)}
    'sample.ts': {'Player': (6, 14), 'constructor': (8, 8), 'takeDamage': (9, 12), 'alive': (13, 13), 'spawn': (15, 18), 'heal': (19, 21), 'onClick': (22, 22)},
    'Sample.cs': {'Zombie': (4, 16), 'Update': (8, 11), 'Attack': (12, 14), 'ToString': (15, 15)},
    'Sample.java': {'Inventory': (2, 9), 'add': (5, 7), 'first': (8, 8)},
    'sample.go': {'Server': (2, 4), 'NewServer': (7, 9), 'Start': (10, 13)},
    'sample.rs': {'new': (5, 7), 'hit': (11, 13), 'main_loop': (15, 15)},
    'sample.cpp': {'Renderer': (3, 10), 'draw': (6, 8), 'count': (12, 14), 'helper': (15, 18)},
    'sample.kt': {'Item': (1, 1), 'Bag': (2, 7), 'add': (3, 5), 'shout': (8, 8)},
    'sample.lua': {'new': (3, 5), 'update': (6, 8), 'helper': (9, 11)},
    'sample.rb': {'Game': (1, 13), 'Player': (2, 12), 'initialize': (3, 5), 'alive?': (6, 8), 'create': (9, 11)},
    'sample.php': {'Cart': (2, 7), 'add': (3, 5), 'total': (6, 6), 'helper': (8, 8)},
    'sample.swift': {'Player': (2, 7), 'init': (3, 3), 'attack': (4, 6)},
}


class Samples(unittest.TestCase):
    def test_samples(self):
        for fn, exp in EXPECT.items():
            syms = codemap.parse_file(os.path.join(S, fn))['sy']
            got = {}
            for s in syms: got.setdefault(s['n'], (s['l'], s['e']))   # first symbol of that name (class before its ctor)
            for name, rng in exp.items():
                with self.subTest(file=fn, name=name):
                    self.assertEqual(got.get(name), rng)

    def test_no_fake_defs_from_strings(self):
        for fn in EXPECT:
            names = {s['n'] for s in codemap.parse_file(os.path.join(S, fn))['sy']}
            self.assertFalse({'fake', 'Fake', 'fakeMethod'} & names, fn)


class Generated(unittest.TestCase):
    def test_every_language_small(self):
        for ext in gen_synthetic.GENS:
            for seed in range(5):
                src, truth = gen_synthetic.make(ext, 'small', seed)
                got = {(s['n'], s['l'], s['e']) for s in codemap_langs.parse(src, ext)}
                for k, n, l, e in truth:
                    with self.subTest(ext=ext, seed=seed, name=n):
                        self.assertIn((n, l, e), got)


class Python(unittest.TestCase):
    SRC = 'import x\n\nclass A:\n    """def fake(): pass"""\n    def m(self,\n          a=(1,\n    2)):\n        def inner():\n            pass\n        return 1\n\n    async def n(self): ...\n\nX = 1\ndef top():\n    s = """\ndef fake2():\n"""\n    return s\n'

    def test_ast_and_fallback_agree(self):
        a = [(s['n'], s['l'], s['e']) for s in codemap.parse_py(self.SRC) if s['k'] in ('func', 'method', 'class')]
        b = [(s['n'], s['l'], s['e']) for s in codemap.parse_py_regex(self.SRC)]
        self.assertEqual(a, b)
        self.assertEqual([x[0] for x in a], ['A', 'm', 'n', 'top'])


class GDScript(unittest.TestCase):
    SRC = 'extends Node\nclass_name Foo\nsignal hit(dmg)\n@export var speed := 2.0\nvar doc = """\nfunc fake():\n"""\n\nfunc _ready() -> void:\n\tpass\n\n\nfunc long_sig(a: int,\n\t\tb: int) -> int:\n\treturn a + b\n\nclass Inner:\n\tfunc x():\n\t\tpass\n'

    def test_gd(self):
        syms = codemap.parse_gd(self.SRC); d = {s['n']: s for s in syms}
        self.assertNotIn('fake', d)
        self.assertEqual((d['_ready']['l'], d['_ready']['e']), (9, 10))
        self.assertEqual((d['long_sig']['l'], d['long_sig']['e']), (13, 15))
        self.assertIn('-> int', d['long_sig']['s'])
        self.assertEqual(d['x']['p'], 'Inner')
        self.assertEqual(d['speed']['k'], 'export')
        self.assertEqual(d['hit']['k'], 'signal')


if __name__ == '__main__':
    unittest.main()
