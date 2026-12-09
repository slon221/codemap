#!/usr/bin/env python3
"""codemap - spis kodu (GDScript + Python) z numerami linii + lista bugow przypietych do funkcji.

Indeks lezy w <projekt>/.codemap/ (index.json, bugs.json). Projekt = najblizszy folder w gore z .codemap,
project.godot albo .git (inaczej biezacy).

Komendy:
  codemap update [--full]        przelicz indeks (tylko zmienione pliki; --full = wszystko)
  codemap outline PLIK [-f]      spis pliku: klasy, funkcje, sygnaly, eksporty, stale (linie od-do); -f = tylko funkcje/klasy/sygnaly
  codemap def NAZWA              gdzie zdefiniowane (dokladna nazwa, potem czesciowa)
  codemap find TEKST             szukaj w nazwach symboli
  codemap refs NAZWA             uzycia nazwy w kodzie: plik:linia + funkcja, w ktorej jest
  codemap show PLIK FUNKCJA      wypisz kod jednej funkcji (z liniami)
  codemap files                  lista plikow z liczba symboli
  codemap todo                   komentarze TODO/FIXME/BUG/HACK
  codemap bug add "opis"         nowy bug (bez miejsca)
  codemap bug list [--all]       otwarte bugi (z aktualna linia funkcji)
  codemap bug at ID PLIK FUNKCJA [notatka]   przypnij bug do funkcji (sprawdza, czy istnieje)
  codemap bug note ID "tekst"    dopisz notatke
  codemap bug done ID ["jak"]    oznacz jako naprawiony
  codemap html [--open]          podglad w przegladarce: .codemap/codemap.html (odswieza sie sam po update/bug/edycji)
  codemap hook                   (dla hooka Claude Code) czyta JSON ze stdin, odswieza edytowany plik
"""
import ast, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

EXT = ('.gd', '.py')
SKIP_DIRS = {'.git', '.godot', '.import', '__pycache__', '.codemap', 'graphify-out', 'node_modules', '.venv', 'venv',
             'env', '.mypy_cache', '.pytest_cache', 'addons', 'site-packages', 'build', 'dist'}
TAG_RE = re.compile(r'#\s*(TODO|FIXME|BUG|HACK|XXX)\b[:\s]*(.*)')

if hasattr(sys.stdout, 'reconfigure'):
    try: sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass


# ------------------------------------------------------------------ projekt / pliki
def find_root(start=None):
    d = os.path.abspath(start or os.getcwd())
    if os.path.isfile(d): d = os.path.dirname(d)
    cur = d
    while True:
        for m in ('.codemap', 'project.godot', '.git'):
            if os.path.exists(os.path.join(cur, m)): return cur
        up = os.path.dirname(cur)
        if up == cur: return d
        cur = up


def cm_dir(root):
    p = os.path.join(root, '.codemap'); os.makedirs(p, exist_ok=True)
    gi = os.path.join(p, '.gitignore')
    if not os.path.exists(gi): open(gi, 'w').write('index.json\ncodemap.html\n')   # indeks + podglad lokalne, bugs.json do repo
    return p


def extra_skips(root):
    f = os.path.join(root, '.codemapignore')
    if not os.path.exists(f): return set(), []
    names, prefixes = set(), []
    for ln in open(f, encoding='utf-8'):
        ln = ln.strip()
        if not ln or ln.startswith('#'): continue
        if ln.startswith('!'): names.add('!' + ln[1:].strip('/'))
        elif '/' in ln.strip('/'): prefixes.append(ln.strip('/').replace('\\', '/'))
        else: names.add(ln.strip('/'))
    return names, prefixes


def walk(root):
    names, prefixes = extra_skips(root)
    skip = (SKIP_DIRS | {n for n in names if not n.startswith('!')}) - {n[1:] for n in names if n.startswith('!')}
    for dp, dns, fns in os.walk(root):
        rel_dp = os.path.relpath(dp, root).replace('\\', '/')
        dns[:] = [d for d in dns if d not in skip and not d.startswith('.')
                  and not any((rel_dp + '/' + d).lstrip('./').startswith(p) for p in prefixes)]
        for f in fns:
            if f.endswith(EXT): yield os.path.join(dp, f)


def rel(root, p): return os.path.relpath(os.path.abspath(p), root).replace('\\', '/')


def read(p):
    with open(p, encoding='utf-8', errors='replace') as fh: return fh.read()


# ------------------------------------------------------------------ parsery
def _sym(kind, name, line, end, sig='', parent=None, extra=None):
    d = {'k': kind, 'n': name, 'l': line, 'e': end, 's': sig.strip()[:160]}
    if parent: d['p'] = parent
    if extra: d['x'] = extra
    return d


def _ends(syms, nlines, lines, is_block):
    """koniec bloku = linia przed nastepnym symbolem o wcieciu <= wlasnemu (pomija puste linie z konca)"""
    for i, s in enumerate(syms):
        if not is_block(s): s['e'] = s['l']; continue
        end = nlines
        for t in syms[i + 1:]:
            if t.get('_ind', 0) <= s.get('_ind', 0): end = t['l'] - 1; break
        while end > s['l'] and (not lines[end - 1].strip() or (lines[end - 1].lstrip().startswith('#') and len(lines[end - 1]) - len(lines[end - 1].lstrip()) <= s.get('_ind', 0))): end -= 1
        s['e'] = end
    for s in syms: s.pop('_ind', None)


GD_RES = [
    ('class_name', re.compile(r'^class_name\s+(\w+)')),
    ('extends', re.compile(r'^extends\s+(.+?)\s*$')),
    ('class', re.compile(r'^(\s*)class\s+(\w+)(.*):')),
    ('signal', re.compile(r'^(\s*)signal\s+(\w+)(.*)')),
    ('func', re.compile(r'^(\s*)(static\s+)?func\s+(\w+)\s*(\([^)]*\)?[^:]*)')),
    ('enum', re.compile(r'^(\s*)enum\s+(\w+)?')),
    ('const', re.compile(r'^(\s*)const\s+(\w+)(.*)')),
    ('var', re.compile(r'^(\s*)((?:@\w+(?:\([^)]*\))?\s*)*)var\s+(\w+)(.*)')),
]


def parse_gd(src):
    lines = src.split('\n'); syms = []; ann = ''
    cls_stack = []   # (indent, name)
    for i, raw in enumerate(lines, 1):
        s = raw.rstrip()
        if not s.strip() or s.lstrip().startswith('#'): continue
        ind = len(raw) - len(raw.lstrip('\t ')); ind = raw[:ind].count('\t') * 4 + raw[:ind].count(' ')
        while cls_stack and ind <= cls_stack[-1][0]: cls_stack.pop()
        parent = cls_stack[-1][1] if cls_stack else None
        st = s.strip()
        if re.match(r'^@\w+(\([^)]*\))?\s*$', st): ann += st + ' '; continue   # adnotacja w osobnej linii
        m = None
        if ind == 0 and (m := GD_RES[0][1].match(st)): syms.append(_sym('class_name', m.group(1), i, i)); continue
        if ind == 0 and (m := GD_RES[1][1].match(st)): syms.append(_sym('extends', m.group(1), i, i)); continue
        if (m := GD_RES[2][1].match(s)):
            d = _sym('class', m.group(2), i, i, st, parent); d['_ind'] = ind; syms.append(d); cls_stack.append((ind, m.group(2))); ann = ''; continue
        if (m := GD_RES[3][1].match(s)):
            d = _sym('signal', m.group(2), i, i, st, parent); d['_ind'] = ind; syms.append(d); continue
        if (m := GD_RES[4][1].match(s)):
            d = _sym('func', m.group(3), i, i, st.rstrip(':'), parent, {'static': 1} if m.group(2) else None); d['_ind'] = ind; syms.append(d); ann = ''; continue
        if (m := GD_RES[5][1].match(s)) and (parent is not None or ind == 0):
            d = _sym('enum', m.group(2) or '(anon)', i, i, st, parent); d['_ind'] = ind; syms.append(d); continue
        is_member = ind == 0 or (cls_stack and ind == cls_stack[-1][0] + 4)
        if is_member and (m := GD_RES[6][1].match(s)):
            d = _sym('const', m.group(2), i, i, st, parent); d['_ind'] = ind; syms.append(d); continue
        if is_member and (m := GD_RES[7][1].match(s)):
            a = (ann + (m.group(2) or '')).strip()
            kind = 'export' if '@export' in a else ('onready' if '@onready' in a else 'var')
            d = _sym(kind, m.group(3), i, i, (a + ' var ' + m.group(3) + m.group(4)).strip(), parent); d['_ind'] = ind; syms.append(d); ann = ''; continue
        ann = ''
    _ends(syms, len(lines), lines, lambda s: s['k'] in ('func', 'class'))
    return syms


def parse_py(src):
    lines = src.split('\n')
    try: tree = ast.parse(src)
    except SyntaxError: return parse_py_regex(src)
    syms = []

    def sig(node):
        return lines[node.lineno - 1].strip().rstrip(':')

    def visit(body, parent=None, depth=0):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                start = n.decorator_list[0].lineno if n.decorator_list else n.lineno
                syms.append(_sym('func' if depth == 0 or parent is None else 'method', n.name, n.lineno, n.end_lineno, sig(n), parent,
                                 {'dec': start} if start != n.lineno else None))
            elif isinstance(n, ast.ClassDef):
                syms.append(_sym('class', n.name, n.lineno, n.end_lineno, sig(n), parent))
                visit(n.body, n.name, depth + 1)
            elif depth == 0 and isinstance(n, (ast.Assign, ast.AnnAssign)):
                tg = n.targets if isinstance(n, ast.Assign) else [n.target]
                for t in tg:
                    for nm in ([t] if isinstance(t, ast.Name) else [e for e in getattr(t, 'elts', []) if isinstance(e, ast.Name)]):
                        if nm.id.isupper() or nm.id[:1].isupper():
                            syms.append(_sym('const', nm.id, n.lineno, n.end_lineno, lines[n.lineno - 1].strip()[:120]))
            elif depth == 0 and isinstance(n, (ast.If, ast.Try)):
                visit(n.body, parent, depth)
                for h in getattr(n, 'handlers', []): visit(h.body, parent, depth)
                visit(getattr(n, 'orelse', []), parent, depth)
    visit(tree.body)
    syms.sort(key=lambda s: s['l'])
    return syms


def parse_py_regex(src):
    lines = src.split('\n'); syms = []; stack = []
    for i, raw in enumerate(lines, 1):
        m = re.match(r'^(\s*)(async\s+)?(def|class)\s+(\w+)', raw)
        if not m: continue
        ind = len(m.group(1))
        while stack and ind <= stack[-1][0]: stack.pop()
        parent = stack[-1][1] if stack and stack[-1][2] == 'class' else None
        d = _sym('class' if m.group(3) == 'class' else ('method' if parent else 'func'), m.group(4), i, i, raw.strip().rstrip(':'), parent)
        d['_ind'] = ind; syms.append(d); stack.append((ind, m.group(4), m.group(3)))
    _ends(syms, len(lines), lines, lambda s: s['k'] in ('func', 'method', 'class'))
    return syms


def todos(src):
    out = []
    for i, ln in enumerate(src.split('\n'), 1):
        m = TAG_RE.search(ln)
        if m: out.append({'l': i, 't': m.group(1), 'm': m.group(2).strip()[:140]})
    return out


def parse_file(p):
    src = read(p)
    syms = parse_gd(src) if p.endswith('.gd') else parse_py(src)
    return {'mt': os.path.getmtime(p), 'n': src.count('\n') + 1, 'sy': syms, 'td': todos(src)}


# ------------------------------------------------------------------ indeks
def load_index(root):
    f = os.path.join(root, '.codemap', 'index.json')
    if os.path.exists(f):
        try: return json.load(open(f, encoding='utf-8'))
        except Exception: pass
    return {'v': 1, 'files': {}}


def save_index(root, idx):
    f = os.path.join(cm_dir(root), 'index.json'); tmp = f + '.tmp'
    json.dump(idx, open(tmp, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False); os.replace(tmp, f)


def update(root, full=False, quiet=False):
    t0 = time.time(); idx = load_index(root); files = idx['files']; seen = set(); n_up = 0
    for p in walk(root):
        r = rel(root, p); seen.add(r)
        if not full and r in files and files[r]['mt'] == os.path.getmtime(p): continue
        try: files[r] = parse_file(p); n_up += 1
        except Exception as ex: print('PARSE_FAIL', r, ex, file=sys.stderr)
    for r in list(files):
        if r not in seen: del files[r]
    save_index(root, idx)
    try: html(root, idx)
    except Exception as ex: print('HTML_FAIL', ex, file=sys.stderr)
    if not quiet: print(f'codemap: {len(files)} plikow, {sum(len(f["sy"]) for f in files.values())} symboli, odswiezono {n_up} ({time.time() - t0:.2f}s) -> {root}')
    return idx


def ensure(root):
    idx = load_index(root)
    if not idx['files']: return update(root, quiet=True)
    # tanie odswiezenie zmienionych plikow (mtime) - zeby linie nie klamaly
    ch = False
    for r, f in list(idx['files'].items()):
        p = os.path.join(root, r)
        if not os.path.exists(p): del idx['files'][r]; ch = True
        elif os.path.getmtime(p) != f['mt']: idx['files'][r] = parse_file(p); ch = True
    if ch: save_index(root, idx)
    return idx


def resolve_file(root, idx, q):
    q = q.replace('\\', '/')
    if os.path.isabs(q) and os.path.exists(q): q = rel(root, q)
    if q in idx['files']: return q
    c = [r for r in idx['files'] if r.endswith('/' + q) or r == q or os.path.basename(r) == q]
    if not c: c = [r for r in idx['files'] if q.lower() in r.lower()]
    if len(c) == 1: return c[0]
    if not c: sys.exit(f'brak pliku: {q}')
    sys.exit('niejednoznaczne: ' + ', '.join(c[:10]))


def short_sig(s):
    """sygnatura bez powtorzonej nazwy: (args) -> typ  /  : typ = wartosc (skrocone)"""
    if s['k'] in ('class_name', 'extends'): return ''
    sg = s['s']; i = sg.find(s['n'])
    rest = sg[i + len(s['n']):].strip() if i >= 0 else ''
    if s['k'] in ('func', 'method', 'signal'): return rest.replace(' -> ', '->')
    if s['k'] == 'enum': return ''
    if i >= 0 and s['k'] in ('export', 'onready'): rest = sg[:sg.find('var ')].replace('@export', '@exp').strip() + ' ' + rest if 'var ' in sg else rest
    return (' ' + rest)[:70] if rest else ''


def fmt(r, s, show_sig=True):
    span = f"{s['l']}" if s['e'] == s['l'] else f"{s['l']}-{s['e']}"
    owner = (s['p'] + '.') if s.get('p') else ''
    return f"{r}:{span}  {s['k']} {owner}{s['n']}{short_sig(s) if show_sig else ''}"


def find_sym(idx, r, name):
    """funkcja/klasa w pliku po nazwie (Klasa.metoda albo metoda)"""
    par, _, nm = name.rpartition('.')
    for s in idx['files'][r]['sy']:
        if s['n'] == nm and (not par or s.get('p') == par) and s['k'] in ('func', 'method', 'class', 'signal', 'var', 'export', 'onready', 'const', 'enum'):
            return s
    return None


def enclosing(syms, line):
    best = None
    for s in syms:
        if s['k'] in ('func', 'method') and s['l'] <= line <= s['e']:
            if best is None or s['l'] >= best['l']: best = s
    return best


# ------------------------------------------------------------------ komendy
def cmd_outline(root, a):
    idx = ensure(root); r = resolve_file(root, idx, a[0]); f = idx['files'][r]; only_f = '-f' in a or '--funcs' in a
    print(f'{r}  ({f["n"]} linii)')
    for s in f['sy']:
        if only_f and s['k'] not in ('func', 'method', 'class', 'signal', 'class_name', 'extends'): continue
        ind = '  ' if s.get('p') else ''
        span = f"{s['l']}" if s['e'] == s['l'] else f"{s['l']}-{s['e']}"
        print(f"{ind}{span:>9}  {s['k']:<8} {s['n']}{short_sig(s)}".rstrip())
    for t in f['td']: print(f"{t['l']:>9}  {t['t']:<10} {t['m']}")


def cmd_def(root, a):
    idx = ensure(root); q = a[0]; par, _, nm = q.rpartition('.')
    hits = [(r, s) for r, f in idx['files'].items() for s in f['sy'] if s['n'] == nm and (not par or s.get('p') == par)]
    if not hits: hits = [(r, s) for r, f in idx['files'].items() for s in f['sy'] if nm.lower() in s['n'].lower()][:40]
    if not hits: print('brak'); return
    for r, s in hits: print(fmt(r, s))


def cmd_find(root, a):
    idx = ensure(root); q = a[0].lower(); n = 0
    for r, f in idx['files'].items():
        for s in f['sy']:
            if q in s['n'].lower(): print(fmt(r, s, False)); n += 1
            if n >= 80: print('... (ucieto)'); return


def cmd_refs(root, a):
    idx = ensure(root); nm = a[0].rpartition('.')[2]; rx = re.compile(r'\b' + re.escape(nm) + r'\b'); n = 0
    for r, f in idx['files'].items():
        src = read(os.path.join(root, r)).split('\n')
        for i, ln in enumerate(src, 1):
            code = ln.split('#', 1)[0]
            if rx.search(code):
                e = enclosing(f['sy'], i)
                is_def = any(s['l'] == i and s['n'] == nm for s in f['sy'])
                print(f"{r}:{i}  [{'DEF' if is_def else (e['n'] if e else 'top')}]  {ln.strip()[:110]}"); n += 1
                if n >= 120: print('... (ucieto)'); return
    if not n: print('brak')


def cmd_show(root, a):
    idx = ensure(root); r = resolve_file(root, idx, a[0]); s = find_sym(idx, r, a[1])
    if not s: sys.exit(f'brak {a[1]} w {r}')
    src = read(os.path.join(root, r)).split('\n'); st = s.get('x', {}).get('dec', s['l']) if s.get('x') else s['l']
    for i in range(st, s['e'] + 1): print(f'{i:>5}  {src[i - 1]}')


def cmd_files(root, a):
    idx = ensure(root)
    for r, f in sorted(idx['files'].items()):
        nf = sum(1 for s in f['sy'] if s['k'] in ('func', 'method'))
        print(f"{r}  {f['n']} linii, {nf} funkcji" + (f", {len(f['td'])} TODO" if f['td'] else ''))


def cmd_todo(root, a):
    idx = ensure(root)
    for r, f in sorted(idx['files'].items()):
        for t in f['td']:
            e = enclosing(f['sy'], t['l'])
            print(f"{r}:{t['l']}  {t['t']}  [{e['n'] if e else 'top'}]  {t['m']}")


# ------------------------------------------------------------------ bugi
def bugs_path(root): return os.path.join(cm_dir(root), 'bugs.json')


def load_bugs(root):
    p = bugs_path(root)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'next': 1, 'bugs': []}


def save_bugs(root, b):
    p = bugs_path(root); json.dump(b, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    # czytelna kopia dla czlowieka
    md = ['# Bugi (codemap)\n']
    for x in b['bugs']:
        st = 'NAPRAWIONY' if x['status'] == 'done' else 'otwarty'
        md.append(f"- **#{x['id']}** [{st}] {x['desc']}")
        for loc in x['at']: md.append(f"  - miejsce: `{loc['file']}` -> `{loc['func']}()`" + (f" - {loc['note']}" if loc.get('note') else ''))
        for n in x['notes']: md.append(f"  - notatka: {n}")
        if x.get('fix'): md.append(f"  - naprawa: {x['fix']}")
    open(os.path.join(root, '.codemap', 'BUGS.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')


def get_bug(b, i):
    for x in b['bugs']:
        if x['id'] == int(i): return x
    sys.exit(f'brak buga #{i}')


def cmd_bug(root, a):
    if not a: a = ['list']
    sub, a = a[0], a[1:]; b = load_bugs(root); today = time.strftime('%Y-%m-%d')
    if sub == 'add':
        x = {'id': b['next'], 'desc': ' '.join(a), 'status': 'open', 'added': today, 'at': [], 'notes': []}
        b['bugs'].append(x); b['next'] += 1; save_bugs(root, b); print(f"dodano bug #{x['id']} (bez miejsca - przypnij: codemap bug at {x['id']} PLIK FUNKCJA)")
    elif sub == 'list':
        idx = ensure(root); show_all = '--all' in a; n = 0
        for x in b['bugs']:
            if x['status'] == 'done' and not show_all: continue
            n += 1
            print(f"#{x['id']} [{'NAPRAWIONY' if x['status'] == 'done' else 'otwarty'}] {x['desc']}  ({x['added']})")
            if not x['at']: print('    miejsce: NIEZNANE - do zlokalizowania')
            for loc in x['at']:
                r = loc['file']; s = find_sym(idx, r, loc['func']) if r in idx['files'] else None
                where = f"{r}:{s['l']}-{s['e']}" if s else f"{r} (UWAGA: {loc['func']} juz nie istnieje - sprawdz)"
                print(f"    miejsce: {where}  {loc['func']}()" + (f"  - {loc['note']}" if loc.get('note') else ''))
            for nt in x['notes']: print(f'    notatka: {nt}')
            if x.get('fix'): print(f"    naprawa: {x['fix']}")
        if not n: print('brak otwartych bugow')
    elif sub == 'at':
        if len(a) < 3: sys.exit('uzycie: codemap bug at ID PLIK FUNKCJA [notatka]')
        idx = ensure(root); x = get_bug(b, a[0]); r = resolve_file(root, idx, a[1]); s = find_sym(idx, r, a[2])
        if not s: sys.exit(f'NIE przypieto: w {r} nie ma "{a[2]}". Sprawdz: codemap outline {r}')
        fn = (s['p'] + '.' + s['n']) if s.get('p') else s['n']
        x['at'] = [l for l in x['at'] if not (l['file'] == r and l['func'] == fn)]
        x['at'].append({'file': r, 'func': fn, 'note': ' '.join(a[3:])}); save_bugs(root, b)
        print(f"#{x['id']} przypiety: {r}:{s['l']}-{s['e']}  {fn}()  OK")
    elif sub == 'note':
        x = get_bug(b, a[0]); x['notes'].append(' '.join(a[1:])); save_bugs(root, b); print('ok')
    elif sub == 'done':
        x = get_bug(b, a[0]); x['status'] = 'done'; x['fix'] = ' '.join(a[1:]) or 'naprawiony'; x['done'] = today; save_bugs(root, b)
        print(f"#{x['id']} oznaczony jako naprawiony")
    elif sub == 'reopen':
        x = get_bug(b, a[0]); x['status'] = 'open'; save_bugs(root, b); print('ok')
    else:
        sys.exit('bug: add | list [--all] | at ID PLIK FUNKCJA [notatka] | note ID tekst | done ID [jak] | reopen ID')


def html(root, idx=None, open_it=False):
    import codemap_html
    p = codemap_html.write(root, idx or load_index(root), load_bugs(root))
    if open_it:
        import webbrowser; webbrowser.open('file:///' + p.replace(os.sep, '/'))
    return p


def html_if_exists(root):
    if os.path.exists(os.path.join(root, '.codemap', 'codemap.html')):
        try: html(root)
        except Exception: pass


def cmd_html(root, a):
    idx = ensure(root); print(html(root, idx, '--open' in a))


def cmd_hook(_root, a):
    """PostToolUse: odswiez tylko edytowany plik, jesli projekt ma juz .codemap. Nigdy nie blokuje."""
    try:
        data = json.load(sys.stdin); p = (data.get('tool_input') or {}).get('file_path') or ''
        if not p.endswith(EXT) or not os.path.exists(p): return
        root = find_root(p)
        if not os.path.isdir(os.path.join(root, '.codemap')): return
        r = rel(root, p)
        if r.startswith('..'): return
        idx = load_index(root); idx['files'][r] = parse_file(p); save_index(root, idx)
        html_if_exists(root)
    except Exception:
        pass


CMDS = {'update': None, 'outline': cmd_outline, 'def': cmd_def, 'find': cmd_find, 'refs': cmd_refs, 'show': cmd_show,
        'files': cmd_files, 'todo': cmd_todo, 'bug': cmd_bug, 'hook': cmd_hook, 'html': cmd_html}
NEED = {'outline': 1, 'def': 1, 'find': 1, 'refs': 1, 'show': 2}


def main(argv):
    if not argv or argv[0] in ('-h', '--help', 'help') or argv[0] not in CMDS: print(__doc__); return
    c, a = argv[0], argv[1:]
    if c == 'hook': cmd_hook(None, a); return
    root = find_root()
    if c == 'update': update(root, full='--full' in a); return
    if len(a) < NEED.get(c, 0): sys.exit(f'za malo argumentow dla {c}\n' + __doc__)
    CMDS[c](root, a)


if __name__ == '__main__':
    main(sys.argv[1:])
