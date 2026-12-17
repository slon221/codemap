"""Synthetic test files for every non-Python/GDScript language, with KNOWN answers.

Each generated file mixes the styles that break naive parsers: braces and fake definitions inside
strings and comments, one-line bodies, Allman braces, multi-line signatures, generics, lambdas
nested inside functions, char literals with braces, keyword-heavy Lua/Ruby bodies.
truth = list of (kind, name, start_line, end_line) for every function/method/container.
"""
import random


class F:
    def __init__(s): s.lines = []; s.truth = []

    def add(s, lines, kind=None, name=None):
        start = len(s.lines) + 1; s.lines += lines
        if kind: s.truth.append((kind, name, start, len(s.lines)))
        return start

    def block(s, kind, name, open_lines, body_fn, close_lines):
        start = len(s.lines) + 1; s.lines += open_lines; body_fn(); s.lines += close_lines
        end = len(s.lines)
        while end > start and not s.lines[end - 1].strip(): end -= 1     # trailing blank lines are not part of the block
        s.truth.append((kind, name, start, end))


def nm(rnd, pre): return f'{pre}{rnd.randrange(10**6):06d}'


# ---------------------------------------------------------------- per language: container + member variants
def ts(rnd, f, n_cls, n_meth):
    f.add(['// TODO: generated', 'import { x } from "./x";', ''])
    for _ in range(n_cls):
        c = nm(rnd, 'Cls')
        def body():
            for _ in range(n_meth):
                m = nm(rnd, 'm'); v = rnd.randrange(4)
                if v == 0: f.add([f'  {m}(a: number, b: string): number {{', '    if (a > 0) { return a; }', '    const s = "function fake() { }";',
                                  '    // fakeMethod() {', '    return 1;', '  }'], 'method', m)
                elif v == 1: f.add([f'  get {m}(): number {{ return this.x; }}'], 'method', m)
                elif v == 2: f.add([f'  async {m}(', '    a: number,', '    b: string', '  ): Promise<void> {',
                                    '    await go(`template ${a} }`);', '  }'], 'method', m)
                else: f.add([f'  static {m}<T>(x: T): T {{', '    return x;', '  }'], 'method', m)
        f.block('class', c, [f'export class {c} extends Base {{', '  private hp = 100;'], body, ['}', ''])
        for _ in range(max(1, n_meth // 2)):
            fn = nm(rnd, 'f'); v = rnd.randrange(3)
            if v == 0: f.add([f'export function {fn}(x: number) {{', '  /* function fake() { */', '  for (let i = 0; i < x; i++) {',
                              '    call(i);', '  }', '  const inner = () => 1;', '  return x;', '}'], 'func', fn)
            elif v == 1: f.add([f'export const {fn} = async (a: number): Promise<number> => {{', '  return a * 2;', '};'], 'func', fn)
            else: f.add([f'const {fn} = (e) => e.value;'], 'func', fn)


def cs(rnd, f, n_cls, n_meth, java=False):
    f.add(['using System;' if not java else 'package gen;', ''])
    if not java: f.add(['namespace Gen.Core', '{'])
    ind = '    ' if not java else ''
    for _ in range(n_cls):
        c = nm(rnd, 'Cls')
        def body():
            for _ in range(n_meth):
                m = nm(rnd, 'M'); v = rnd.randrange(5)
                if v == 0: f.add([f'{ind}    public int {m}(int a, string b)', f'{ind}    {{', f'{ind}        var s = "void Fake() {{";',
                                  f'{ind}        if (a > 0) {{ return a; }}', f'{ind}        return 0;', f'{ind}    }}'], 'method', m)
                elif v == 1: f.add([f'{ind}    private static bool {m}(float x) {{ return x > 0; }}'], 'method', m)
                elif v == 2 and not java: f.add([f'{ind}    public override string {m}() => $"{{Id}}";'], 'method', m)
                elif v == 3: f.add([f'{ind}    protected List<T> {m}<T>(T item, int n) {{' if not java else f'{ind}    protected <T> List<T> {m}(T item, int n) {{',
                                    f'{ind}        // void Fake() {{', f"{ind}        char c = '}}';", f'{ind}        return new List<T>();', f'{ind}    }}'], 'method', m)
                else:
                    pre = [f'{ind}    @Override'] if java else []
                    f.lines += pre
                    f.add([f'{ind}    void {m}(', f'{ind}        int a,', f'{ind}        int b)', f'{ind}    {{', f'{ind}    }}'], 'method', m)
        kw = 'public class' if rnd.random() < .7 else 'internal sealed class'
        if java: kw = 'public class'
        f.block('class', c, [f'{ind}{kw} {c} : Base' if not java else f'public class {c} extends Base', f'{ind}{{',
                             f'{ind}    private int hp = 100;'], body, [f'{ind}}}', ''])
    if not java: f.add(['}'])


def java(rnd, f, n_cls, n_meth): cs(rnd, f, n_cls, n_meth, java=True)


def kotlin(rnd, f, n_cls, n_meth):
    f.add(['package gen', ''])
    for _ in range(n_cls):
        c = nm(rnd, 'Cls')
        def body():
            for _ in range(n_meth):
                m = nm(rnd, 'm'); v = rnd.randrange(3)
                if v == 0: f.add([f'    fun {m}(a: Int): Int {{', '        val s = "fun fake() {"', '        if (a > 0) { return a }', '        return 0', '    }'], 'method', m)
                elif v == 1: f.add([f'    fun {m}() = 42'], 'method', m)
                else: f.add([f'    private suspend fun {m}(', '        a: Int,', '        b: String', '    ): Boolean {', '        return true', '    }'], 'method', m)
        f.block('class', c, [f'class {c}(val id: Int) : Base() {{'], body, ['}', ''])
        fn = nm(rnd, 'f'); f.add([f'fun {fn}(x: Int): Int {{', '    return x', '}', ''][:3], 'func', fn); f.add([''])


def swift(rnd, f, n_cls, n_meth):
    for _ in range(n_cls):
        c = nm(rnd, 'Cls')
        def body():
            for _ in range(n_meth):
                m = nm(rnd, 'm'); v = rnd.randrange(3)
                if v == 0: f.add([f'    func {m}(_ a: Int) -> Int {{', '        let s = "func fake() {"', '        return a', '    }'], 'method', m)
                elif v == 1: f.add([f'    static func {m}() {{}}'], 'method', m)
                else: f.add([f'    private func {m}(', '        a: Int,', '        b: String', '    ) -> Bool {', '        return true', '    }'], 'method', m)
        f.block('class', c, [f'class {c}: Base {{', '    var hp = 100'], body, ['}', ''])


def go(rnd, f, n_cls, n_meth):
    f.add(['package gen', ''])
    for _ in range(n_cls):
        c = nm(rnd, 'Cls')
        f.add([f'type {c} struct {{', '\tid int', '}', ''][:3], 'struct', c); f.add([''])
        for _ in range(n_meth):
            m = nm(rnd, 'M'); v = rnd.randrange(3)
            if v == 0: f.add([f'func (s *{c}) {m}(a int) error {{', '\tx := "func fake() {"', '\tif a > 0 {', '\t\treturn nil', '\t}', '\treturn nil', '}'], 'func', m)
            elif v == 1: f.add([f'func (s {c}) {m}() int {{ return 1 }}'], 'func', m)
            else: f.add([f'func {m}(', '\ta int,', '\tb string,', ') (int, error) {', '\tr := `raw } string`', '\treturn 0, nil', '}'], 'func', m)
            f.add([''])


def rust(rnd, f, n_cls, n_meth):
    for _ in range(n_cls):
        c = nm(rnd, 'Cls')
        f.add([f'pub struct {c}<\'a> {{', "    name: &'a str,", '}'], 'struct', c)
        def body():
            for _ in range(n_meth):
                m = nm(rnd, 'm'); v = rnd.randrange(3)
                if v == 0: f.add([f"    pub fn {m}(&self, x: u32) -> u32 {{", "        let c = '}';", '        let s = "fn fake() {";', '        x + 1', '    }'], 'method', m)
                elif v == 1: f.add([f'    fn {m}(&self) -> u32 {{ 1 }}'], 'method', m)
                else: f.add([f"    pub async fn {m}<'b>(", "        &mut self,", "        v: &'b str,", '    ) -> Option<&\'b str> {', '        Some(v)', '    }'], 'method', m)
        f.block('impl', c, [f"impl<'a> {c}<'a> {{"], body, ['}', ''])
        fn = nm(rnd, 'f'); f.add([f'pub fn {fn}() {{', '    // fn fake() {', '}'], 'func', fn); f.add([''])


def cpp(rnd, f, n_cls, n_meth):
    f.add(['#include <vector>', '', 'namespace gen {', ''])
    for _ in range(n_cls):
        c = nm(rnd, 'Cls'); outs = []
        def body():
            f.add(['public:'])
            for _ in range(n_meth):
                m = nm(rnd, 'm'); v = rnd.randrange(3)
                if v == 0: f.add([f'    int {m}(int a, int b) {{', '        if (a) { return b; }', '        const char* s = "void fake() {";', '        return a;', '    }'], 'method', m)
                elif v == 1: f.add([f'    virtual void {m}() {{}}'], 'method', m)
                else: f.add([f'    int {m}(int a) const;']); outs.append(m)
        f.block('class', c, [f'class {c} : public Base {{'], body, ['};', ''])
        for m in outs:
            f.add([f'int {c}::{m}(int a) const', '{', "    char ch = '}';", '    return a;', '}'], 'method', m); f.add([''])
        fn = nm(rnd, 'f'); f.add([f'static void {fn}(int a,', '                int b) {', '    /* void fake() { */', '}'], 'func', fn); f.add([''])
    f.add(['}'])


def php(rnd, f, n_cls, n_meth):
    f.add(['<?php', ''])
    for _ in range(n_cls):
        c = nm(rnd, 'Cls')
        def body():
            for _ in range(n_meth):
                m = nm(rnd, 'm'); v = rnd.randrange(3)
                if v == 0: f.add([f'    public function {m}($a) {{', '        $s = "function fake() {";', '        # function fake2() {', '        return $a;', '    }'], 'method', m)
                elif v == 1: f.add([f'    private static function {m}(): int {{ return 0; }}'], 'method', m)
                else: f.add([f'    protected function {m}(', '        int $a,', '        string $b', '    ): bool', '    {', '        return true;', '    }'], 'method', m)
        f.block('class', c, [f'class {c} extends Base', '{'], body, ['}', ''])
        fn = nm(rnd, 'f'); f.add([f'function {fn}($a) {{ return $a; }}'], 'func', fn); f.add([''])


def lua(rnd, f, n_cls, n_meth):
    for _ in range(n_cls):
        c = nm(rnd, 'Cls'); f.add([f'local {c} = {{}}', '-- TODO: generated', ''])
        for _ in range(n_meth):
            m = nm(rnd, 'm'); v = rnd.randrange(3)
            if v == 0: f.add([f'function {c}.{m}(a, b)', '  if a then', '    for i = 1, b do', '      print(i)', '    end', '  elseif b then', '    return "end"', '  end', '  return a', 'end'], 'func', m)
            elif v == 1: f.add([f'function {c}:{m}(dt)', '  local s = [[ function fake() end ]]', '  repeat dt = dt - 1 until dt < 0', 'end'], 'func', m)
            else: f.add([f'local {m} = function(x)', '  while x > 0 do x = x - 1 end', '  return x', 'end'], 'func', m)
            f.add([''])


def ruby(rnd, f, n_cls, n_meth):
    for _ in range(n_cls):
        c = nm(rnd, 'Cls')
        def body():
            for _ in range(n_meth):
                m = nm(rnd, 'm'); v = rnd.randrange(3)
                if v == 0: f.add([f'    def {m}(a)', '      return 0 if a.nil?', '      a.each do |x|', '        puts x', '      end', '      a', '    end'], 'method', m)
                elif v == 1: f.add([f'    def self.{m}', '      if true', '        1', '      end', '    end'], 'method', m)
                else: f.add([f'    def {m}?', '      # def fake', '      true', '    end'], 'method', m + '?')
        f.add(['module Gen'])
        f.block('class', c, [f'  class {c} < Base'], body, ['  end'])
        f.add(['end', ''])


GENS = {'.ts': ts, '.cs': cs, '.java': java, '.kt': kotlin, '.swift': swift, '.go': go, '.rs': rust, '.cpp': cpp, '.php': php,
        '.lua': lua, '.rb': ruby}


def make(ext, size, seed):
    """size: 'small' (1 class, 3 members), 'medium' (a typical source file, ~150-400 lines) or 'big' (thousands of members)"""
    rnd = random.Random(seed); f = F()
    n_cls, n_meth = {'small': (1, 3), 'medium': (3, 12), 'big': (150, 25)}[size]
    GENS[ext](rnd, f, n_cls, n_meth)
    return '\n'.join(f.lines) + '\n', f.truth
