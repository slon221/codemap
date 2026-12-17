"""codemap accuracy benchmark -> tests/results.json (+ charts via make_charts.py)

  python tests/bench.py --py DIR [DIR...] --gd DIR --godot PATH_TO_GODOT_EXE [--out tests/results.json]

Ground truth (never codemap itself):
  Python   : the CPython `ast` module (module-level + class-level defs, like codemap).
             codemap's main Python parser *is* ast-based, so the interesting number is the regex
             fallback (used when a file does not parse) - both are reported.
  GDScript : the Godot engine itself - each script is loaded and asked for its own method/signal list.
  others   : generated files with known answers (tests/gen_synthetic.py), small and big.
Results contain only counts and sizes - no file names, no code.
"""
import argparse, ast, json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import codemap, codemap_langs, gen_synthetic

FUNCS = ('func', 'method')
LANG_NAMES = {'.ts': 'TypeScript/JS', '.cs': 'C#', '.java': 'Java', '.kt': 'Kotlin', '.swift': 'Swift', '.go': 'Go', '.rs': 'Rust',
              '.cpp': 'C/C++', '.php': 'PHP', '.lua': 'Lua', '.rb': 'Ruby'}


def blank_stats():
    return {'files': 0, 'lines': 0, 'bytes': 0, 'max_bytes': 0, 'max_lines': 0, 'truth': 0, 'found': 0, 'missed': 0,
            'false_pos': 0, 'end_ok': 0, 'end_checked': 0, 'containers_truth': 0, 'containers_found': 0, 'seconds': 0.0,
            'parse_errors': 0}


def add_file(st, src):
    b = len(src.encode('utf-8')); n = src.count('\n') + 1
    st['files'] += 1; st['lines'] += n; st['bytes'] += b; st['max_bytes'] = max(st['max_bytes'], b); st['max_lines'] = max(st['max_lines'], n)


def score(st, truth, got, ends=True):
    """truth/got: lists of (kind, name, start, end). Functions matched on (name, start); containers on (name, start)."""
    tf = {(n, l): e for k, n, l, e in truth if k in FUNCS}; gf = {(n, l): e for k, n, l, e in got if k in FUNCS}
    st['truth'] += len(tf); hit = tf.keys() & gf.keys()
    st['found'] += len(hit); st['missed'] += len(tf.keys() - gf.keys()); st['false_pos'] += len(gf.keys() - tf.keys())
    if ends:
        st['end_checked'] += len(hit); st['end_ok'] += sum(1 for h in hit if tf[h] == gf[h])
    tc = {(n, l) for k, n, l, e in truth if k not in FUNCS}; gc = {(n, l) for k, n, l, e in got if k not in FUNCS}
    st['containers_truth'] += len(tc); st['containers_found'] += len(tc & gc)


def as_tuples(syms):
    return [('func' if s['k'] in FUNCS else s['k'], s['n'], s['l'], s['e']) for s in syms
            if s['k'] in FUNCS or s['k'] in codemap_langs.CONTAINERS]


# ------------------------------------------------------------------ Python
def py_truth(src):
    out = []
    def visit(body, in_class):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)): out.append(('func', n.name, n.lineno, n.end_lineno))
            elif isinstance(n, ast.ClassDef):
                out.append(('class', n.name, n.lineno, n.end_lineno)); visit(n.body, True)
            elif not in_class and isinstance(n, (ast.If, ast.Try)):
                visit(n.body, False); visit(n.orelse, False)
                for h in getattr(n, 'handlers', []): visit(h.body, False)
                visit(getattr(n, 'finalbody', []), False)
    visit(ast.parse(src).body, False)
    return out


def bench_python(dirs):
    res = {'main': blank_stats(), 'regex_fallback': blank_stats()}
    for d in dirs:
        for dp, _, fns in os.walk(d):
            for fn in fns:
                if not fn.endswith('.py'): continue
                src = codemap.read(os.path.join(dp, fn))
                try: truth = py_truth(src)
                except SyntaxError: res['main']['parse_errors'] += 1; continue
                for key, parser in (('main', codemap.parse_py), ('regex_fallback', codemap.parse_py_regex)):
                    st = res[key]; add_file(st, src); t0 = time.perf_counter()
                    got = as_tuples(parser(src)); st['seconds'] += time.perf_counter() - t0
                    score(st, truth, got)
    return res


# ------------------------------------------------------------------ GDScript (truth from Godot)
GODOT_SCRIPT = r'''extends Node
func _ready():
	var args := OS.get_cmdline_user_args()
	var lst := FileAccess.get_file_as_string(args[0]).split("\n", false)
	var out := {}
	for p0 in lst:
		var p: String = p0.strip_edges()
		var s = load(p)
		if s == null or not (s is GDScript):
			out[p] = null
			continue
		var own := []
		var base = s.get_base_script()
		var inherited := {}
		if base != null:
			for m in base.get_script_method_list(): inherited[m.name] = true
		var text := FileAccess.get_file_as_string(p)
		for m in s.get_script_method_list():
			if m.name.begins_with("@"): continue   # engine-generated property setters/getters, not source functions
			# inherited from a base script -> count only if this file overrides it
			if not inherited.has(m.name) or text.contains("func " + m.name + "("): own.append(m.name)
		var sig := []
		for x in s.get_script_signal_list(): sig.append(x.name)
		out[p] = {"methods": own, "signals": sig}
	var f := FileAccess.open(args[1], FileAccess.WRITE)
	f.store_string(JSON.stringify(out))
	f.close()
	get_tree().quit()
'''


def bench_gd(project, godot):
    files = []
    for p in codemap.walk(project, ('.gd',)):
        if 'codemap_bench_tmp' not in p: files.append(p)
    import shutil
    tmp = tempfile.mkdtemp(); lst = os.path.join(tmp, 'list.txt'); outp = os.path.join(tmp, 'out.json')
    bdir = os.path.join(project, 'codemap_bench_tmp'); os.makedirs(bdir, exist_ok=True)   # removed right after the run
    open(os.path.join(bdir, 'truth.gd'), 'w').write(GODOT_SCRIPT)
    open(os.path.join(bdir, 'truth.tscn'), 'w').write('[gd_scene format=3]\n\n[ext_resource type="Script" path="res://codemap_bench_tmp/truth.gd" id="1"]\n\n'
                                                     '[node name="T" type="Node"]\nscript = ExtResource("1")\n')
    open(lst, 'w', encoding='utf-8', newline='\n').write('\n'.join('res://' + codemap.rel(project, p) for p in files))
    try:
        subprocess.run([godot, '--headless', '--path', project, 'res://codemap_bench_tmp/truth.tscn', '--', lst, outp], capture_output=True, timeout=900)
    finally:
        shutil.rmtree(bdir, ignore_errors=True)
    truth = json.load(open(outp, encoding='utf-8'))
    st = blank_stats(); sig = {'truth': 0, 'found': 0, 'false_pos': 0}; skipped = 0
    for p in files:
        t = truth.get('res://' + codemap.rel(project, p))
        if not t: skipped += 1; continue
        src = codemap.read(p); add_file(st, src); t0 = time.perf_counter()
        syms = codemap.parse_gd(src); st['seconds'] += time.perf_counter() - t0
        top = [s for s in syms if not s.get('p')]          # Godot lists the script's own (top-level) methods
        got = {s['n'] for s in top if s['k'] == 'func'}; want = set(t['methods'])
        st['truth'] += len(want); st['found'] += len(want & got); st['missed'] += len(want - got); st['false_pos'] += len(got - want)
        gs = {s['n'] for s in top if s['k'] == 'signal'}; ws = set(t['signals'])
        sig['truth'] += len(ws); sig['found'] += len(ws & gs); sig['false_pos'] += len(gs - ws)
    st['signals'] = sig; st['skipped_by_godot'] = skipped
    return st


# ------------------------------------------------------------------ other languages (synthetic, known answers)
def bench_synth(small_n=20, big_n=2):
    res = {}
    for ext in gen_synthetic.GENS:
        lang = LANG_NAMES[ext]
        r = {'small': blank_stats(), 'big': blank_stats()}
        for size, n in (('small', small_n), ('big', big_n)):
            for seed in range(n):
                src, truth = gen_synthetic.make(ext, size, seed * 7919 + len(ext))
                st = r[size]; add_file(st, src); t0 = time.perf_counter()
                got = as_tuples(codemap_langs.parse(src, ext)); st['seconds'] += time.perf_counter() - t0
                score(st, [('func' if k in FUNCS else k, n_, l, e) for k, n_, l, e in truth], got)
        res[lang] = r
    return res


# ------------------------------------------------------------------ tokens + speed vs. the "normal" way
def bench_cost(project, sample=25):
    """For EVERY function in the project, the text an agent has to read to find and read it:
         normal  : grep for the definition + read the whole file (Read-tool style, line-number prefix per line)
         codemap : `codemap def NAME` + `codemap show FILE NAME`
       Also 'learn a file's structure': whole file vs `codemap outline FILE -f`.
       Tokens ~ chars / 4 (rough, same factor for both sides). Speed: wall time of real CLI calls on a sample."""
    import random, shutil, re as _re
    idx = codemap.update(project, quiet=True); files = idx['files']
    src = {r: codemap.read(os.path.join(project, r)) for r in files}
    read_cost = lambda text: sum(len(l) + 7 for l in text.split('\n'))          # "  123\t" prefix like an editor Read tool
    out = {'functions': 0, 'normal_chars': 0, 'codemap_chars': 0, 'outline_normal_chars': 0, 'outline_codemap_chars': 0}
    defs = {}
    for r, f in files.items():
        for sy in f['sy']:
            if sy['k'] in FUNCS: defs.setdefault(sy['n'], []).append((r, sy))
    for r, f in files.items():
        lines = src[r].split('\n')
        out['outline_normal_chars'] += read_cost(src[r])
        out['outline_codemap_chars'] += sum(len(codemap.fmt(r, sy)) + 1 for sy in f['sy'] if sy['k'] in codemap.BLOCK)
        for sy in f['sy']:
            if sy['k'] not in FUNCS: continue
            out['functions'] += 1; name = sy['n']
            rx = _re.compile(r'\b(def|func|function|fn|fun)\s+' + _re.escape(name) + r'\b')
            grep = sum(len(r2) + 8 + len(l) for r2 in files for l in src[r2].split('\n') if rx.search(l))
            out['normal_chars'] += grep + read_cost(src[r])
            dout = sum(len(codemap.fmt(r2, s2)) + 1 for r2, s2 in defs.get(name, []))
            body = '\n'.join(lines[sy['l'] - 1:sy['e']])
            out['codemap_chars'] += dout + read_cost(body)
    # speed: real processes
    rnd = random.Random(1); allf = [(r, sy) for r, f in files.items() for sy in f['sy'] if sy['k'] in FUNCS]
    pick = rnd.sample(allf, min(sample, len(allf))); tool = os.path.join(os.path.dirname(HERE), 'codemap.py')
    grep = shutil.which('grep')
    exts = sorted({os.path.splitext(r)[1] for r in files})
    def run(cmd):
        t0 = time.perf_counter(); subprocess.run(cmd, cwd=project, capture_output=True); return time.perf_counter() - t0
    t_cm = t_norm = 0.0
    for r, sy in pick:
        t_cm += run([sys.executable, tool, 'def', sy['n']]) + run([sys.executable, tool, 'show', r, sy['n']])
        if grep: t_norm += run([grep, '-rn', '-E'] + [f'--include=*{e}' for e in exts] + [r'(def|func|function|fn|fun)\s+' + sy['n'], '.'])   # code files only, fair to grep
        t0 = time.perf_counter(); open(os.path.join(project, r), encoding='utf-8', errors='replace').read(); t_norm += time.perf_counter() - t0
    out['speed_sample'] = len(pick); out['codemap_ms_per_lookup'] = 1000 * t_cm / len(pick); out['normal_ms_per_lookup'] = 1000 * t_norm / len(pick)
    out['grep_tool'] = os.path.basename(grep) if grep else None
    t0 = time.perf_counter(); codemap.update(project, full=True, quiet=True); out['full_index_seconds'] = time.perf_counter() - t0
    out['files'] = len(files); out['lines'] = sum(f['n'] for f in files.values())
    return out


def bench_cost_synth(n_files=15, sample=15):
    """token + speed comparison for every generated language: a throw-away project of typical-size files"""
    import shutil
    out = {}
    for ext, lang in LANG_NAMES.items():
        d = tempfile.mkdtemp(prefix='cm_cost_')
        try:
            for i in range(n_files):
                src, _ = gen_synthetic.make(ext, 'medium', 1000 + i)
                open(os.path.join(d, f'f{i}{ext}'), 'w', encoding='utf-8', newline='\n').write(src)
            out[lang] = bench_cost(d, sample)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        print('cost', lang, 'done')
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--py', nargs='*', default=[]); ap.add_argument('--gd'); ap.add_argument('--godot')
    ap.add_argument('--cost', nargs='*', default=[]); ap.add_argument('--only-cost-synth', action='store_true'); ap.add_argument('--out', default=os.path.join(HERE, 'results.json')); a = ap.parse_args()
    if a.only_cost_synth:                      # add the per-language cost to an existing results file
        R = json.load(open(a.out, encoding='utf-8')); R['cost_synth'] = bench_cost_synth()
        json.dump(R, open(a.out, 'w', encoding='utf-8'), indent=1); return
    R = {'date': time.strftime('%Y-%m-%d'), 'python': None, 'gdscript': None}
    if a.py: R['python'] = bench_python(a.py); print('python done')
    if a.gd and a.godot: R['gdscript'] = bench_gd(a.gd, a.godot); print('gdscript done')
    R['synthetic'] = bench_synth(); print('synthetic done')
    R['cost_synth'] = bench_cost_synth()
    R['cost'] = {}
    for i, d in enumerate(a.cost):
        c = bench_cost(d); R['cost'][f'project_{i + 1}'] = c
        print(f"cost project_{i+1}: {c['functions']} funcs, tokens normal {c['normal_chars']//4} vs codemap {c['codemap_chars']//4} "
              f"({100 - 100*c['codemap_chars']/max(1,c['normal_chars']):.1f}% less); outline {c['outline_normal_chars']//4} vs {c['outline_codemap_chars']//4}; "
              f"lookup {c['normal_ms_per_lookup']:.0f} ms vs {c['codemap_ms_per_lookup']:.0f} ms; full index {c['full_index_seconds']:.2f}s")
    json.dump(R, open(a.out, 'w', encoding='utf-8'), indent=1)
    def pr(name, s):
        pct = lambda x, y: f'{100 * x / y:6.2f}%' if y else '   -   '
        print(f"{name:<28} files {s['files']:>5}  lines {s['lines']:>8}  funcs {s['truth']:>6}  found {pct(s['found'], s['truth'])}"
              f"  missed {s['missed']:>4}  false+ {s['false_pos']:>4}  ends ok {pct(s['end_ok'], s['end_checked'])}  {s['seconds']:.2f}s")
    if R['python']:
        for k, s in R['python'].items(): pr('Python ' + k, s)
    if R['gdscript']: pr('GDScript (vs Godot)', R['gdscript']); print('   signals', R['gdscript']['signals'], 'skipped', R['gdscript']['skipped_by_godot'])
    for lang, r in R['synthetic'].items():
        for size, s in r.items(): pr(f'{lang} {size}', s)


if __name__ == '__main__':
    main()
