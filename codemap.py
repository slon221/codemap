#!/usr/bin/env python3
"""codemap - a line-numbered map of your code (GDScript + Python) and a bug list pinned to functions.

Built for AI coding agents (Claude Code): instead of reading whole files, ask for the outline,
the definition or a single function and read only the lines you need.

The index lives in <project>/.codemap/ (index.json, bugs.json). The project root is the nearest
folder upwards that has .codemap, project.godot or .git (otherwise the current folder).

Commands:
  codemap update [--full]        (re)build the index (changed files only; --full = everything)
  codemap outline FILE [-f]      classes, functions, signals, exports, consts with line ranges; -f = functions/classes/signals only
  codemap def NAME               where NAME is defined (exact, then partial); Class.method works
  codemap find TEXT              search symbol names
  codemap refs NAME              usages: file:line [enclosing function] + Godot .tscn signal connections
  codemap show FILE FUNC         print one function with line numbers
  codemap files                  files with line / function counts
  codemap todo                   TODO / FIXME / BUG / HACK comments with their function
  codemap bug add "text"         new bug (no location yet)
  codemap bug list [--all]       open bugs with the CURRENT lines of their functions
  codemap bug at ID FILE FUNC [note]   pin a bug to a function (checks that it exists)
  codemap bug note ID "text"     add a note
  codemap bug done ID ["how"]    mark as fixed (reopen ID to undo)
  codemap html [--open]          browser view: .codemap/codemap.html (auto-refreshes on update/bug/edit)
  codemap hook                   (for the Claude Code hook) reads JSON on stdin, re-indexes the edited file
"""
import ast, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import codemap_langs

EXT = ('.gd', '.py') + tuple(codemap_langs.LANGS)
BLOCK = ('func', 'method', 'class', 'signal', 'class_name', 'extends') + codemap_langs.CONTAINERS
SKIP_DIRS = {'.git', '.godot', '.import', '__pycache__', '.codemap', 'graphify-out', 'node_modules', '.venv', 'venv',
             'env', '.mypy_cache', '.pytest_cache', 'addons', 'site-packages', 'build', 'dist', 'target', 'bin', 'obj',
             'vendor', 'Library', 'Temp', 'Logs', '.next', '.nuxt', 'coverage', 'Pods', 'DerivedData', '.gradle'}
TAG_RE = re.compile(r'(?:#|//|--|/\*|\*)\s*(TODO|FIXME|BUG|HACK|XXX)\b[:\s]*(.*)')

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
    if not os.path.exists(gi): open(gi, 'w').write('index.json\ncodemap.html\n')   # index + viewer stay local, bugs.json goes in the repo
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


def walk(root, exts=EXT):
    names, prefixes = extra_skips(root)
    skip = (SKIP_DIRS | {n for n in names if not n.startswith('!')}) - {n[1:] for n in names if n.startswith('!')}
    for dp, dns, fns in os.walk(root):
        rel_dp = os.path.relpath(dp, root).replace('\\', '/')
        dns[:] = [d for d in dns if d not in skip and not d.startswith('.')
                  and not any((rel_dp + '/' + d).lstrip('./').startswith(p) for p in prefixes)]
        for f in fns:
            if f.endswith(exts): yield os.path.join(dp, f)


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
    """block end = the line before the next symbol indented <= its own (trailing blank lines skipped)"""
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


def _close_sig(st):
    """'func a(x, y) -> int: body' -> 'func a(x, y) -> int' (cut at the colon after the balanced parentheses)"""
    depth = 0
    for k, ch in enumerate(st):
        if ch == '(': depth += 1
        elif ch == ')':
            depth -= 1
            if depth == 0: return st[:k + 1] + st[k + 1:].split(':')[0].rstrip()
    return st


def parse_gd(src):
    lines = src.split('\n'); syms = []; ann = ''
    cls_stack = []   # (indent, name)
    in_str = False   # inside a """ multi-line string
    for i, raw in enumerate(lines, 1):
        s = raw.rstrip()
        q3 = s.count('"""') + s.count("'''")
        if in_str:
            if q3 % 2: in_str = False
            continue
        if q3 % 2 and not s.lstrip().startswith('#'): in_str = True   # string opens here, symbol on this line still counts
        if not s.strip() or s.lstrip().startswith('#'): continue
        ind = len(raw) - len(raw.lstrip('\t ')); ind = raw[:ind].count('\t') * 4 + raw[:ind].count(' ')
        while cls_stack and ind <= cls_stack[-1][0]: cls_stack.pop()
        parent = cls_stack[-1][1] if cls_stack else None
        st = s.strip()
        if re.match(r'^@\w+(\([^)]*\))?\s*$', st): ann += st + ' '; continue   # annotation on its own line
        m = None
        if ind == 0 and (m := GD_RES[0][1].match(st)): syms.append(_sym('class_name', m.group(1), i, i)); continue
        if ind == 0 and (m := GD_RES[1][1].match(st)): syms.append(_sym('extends', m.group(1), i, i)); continue
        if (m := GD_RES[2][1].match(s)):
            d = _sym('class', m.group(2), i, i, st, parent); d['_ind'] = ind; syms.append(d); cls_stack.append((ind, m.group(2))); ann = ''; continue
        if (m := GD_RES[3][1].match(s)):
            d = _sym('signal', m.group(2), i, i, st, parent); d['_ind'] = ind; syms.append(d); continue
        if (m := GD_RES[4][1].match(s)):
            if st.count('(') > st.count(')'):   # signature split over several lines
                j = i
                while j < len(lines) and j < i + 12 and st.count('(') > st.count(')'):
                    st += ' ' + lines[j].strip(); j += 1
                st = _close_sig(re.sub(r'\s+', ' ', st))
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


def _py_logical(lines):
    """for every line: True if it starts a new logical line (not inside a multi-line string or open brackets)"""
    starts = []; q = None; depth = 0
    for raw in lines:
        starts.append(q is None and depth == 0)
        i = 0; n = len(raw)
        while i < n:
            if q:
                if raw.startswith(q, i): i += len(q); q = None; continue
                if raw[i] == '\\': i += 2; continue
                i += 1; continue
            c = raw[i]
            if c == '#': break
            if raw.startswith(('"""', "'''"), i): q = raw[i:i + 3]; i += 3; continue
            if c in '"\'':
                j = i + 1
                while j < n and raw[j] != c:
                    j += 2 if raw[j] == '\\' else 1
                i = j + 1; continue
            if c in '([{': depth += 1
            elif c in ')]}': depth = max(0, depth - 1)
            i += 1
        if q and len(q) == 1: q = None
    return starts


def parse_py_regex(src):
    """fallback for files that do not parse: indentation-based, skips strings and bracket continuations"""
    lines = src.split('\n'); syms = []; stack = []; logical = _py_logical(lines)
    for i, raw in enumerate(lines, 1):
        if not logical[i - 1]: continue
        m = re.match(r'^(\s*)(async\s+)?(def|class)\s+(\w+)', raw)
        if not raw.strip() or raw.lstrip().startswith('#'): continue
        ind = len(raw) - len(raw.lstrip())
        while stack and ind <= stack[-1][0]: stack.pop()
        if not m: continue
        if stack and stack[-1][2] == 'def':
            stack.append((ind, m.group(4), 'def')); continue          # nested function inside a function - not indexed (same as ast parser)
        parent = stack[-1][1] if stack and stack[-1][2] == 'class' else None
        d = _sym('class' if m.group(3) == 'class' else ('method' if parent else 'func'), m.group(4), i, i, raw.strip().rstrip(':'), parent)
        d['_ind'] = ind; syms.append(d); stack.append((ind, m.group(4), m.group(3)))
    for s in syms:   # block ends at the last body line before the next logical line indented <= the def
        end = s['l']; ind = s.pop('_ind')
        for j in range(s['l'], len(lines)):
            raw = lines[j]
            if not raw.strip() or (logical[j] and raw.lstrip().startswith('#')): continue
            if logical[j] and len(raw) - len(raw.lstrip()) <= ind: break
            end = j + 1
        s['e'] = end
    return syms


def todos(src):
    out = []
    for i, ln in enumerate(src.split('\n'), 1):
        m = TAG_RE.search(ln)
        if m: out.append({'l': i, 't': m.group(1), 'm': m.group(2).strip()[:140]})
    return out


def parse_file(p):
    src = read(p)
    ext = os.path.splitext(p)[1].lower()
    syms = parse_gd(src) if ext == '.gd' else parse_py(src) if ext == '.py' else codemap_langs.parse(src, ext)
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
    if not quiet: print(f'codemap: {len(files)} files, {sum(len(f["sy"]) for f in files.values())} symbols, {n_up} re-indexed ({time.time() - t0:.2f}s) -> {root}')
    return idx


def ensure(root):
    idx = load_index(root)
    if not idx['files']: return update(root, quiet=True)
    # cheap refresh of changed files (mtime) so line numbers never lie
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
    full = q if os.path.isabs(q) else os.path.join(os.getcwd(), q)
    if os.path.isfile(full) and full.lower().endswith(EXT):   # file not indexed yet (new) -> index it now
        r = rel(root, full)
        if not r.startswith('..'):
            idx['files'][r] = parse_file(full); save_index(root, idx); return r
    c = [r for r in idx['files'] if r.endswith('/' + q) or r == q or os.path.basename(r) == q]
    if not c: c = [r for r in idx['files'] if q.lower() in r.lower()]
    if len(c) == 1: return c[0]
    if not c: sys.exit(f'no such file: {q}')
    sys.exit('ambiguous: ' + ', '.join(c[:10]))


def short_sig(s):
    """signature without the repeated name: (args) -> type  /  : type = value (shortened)"""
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
    """function/class in a file by name (Class.method or method)"""
    par, _, nm = name.rpartition('.')
    for s in idx['files'][r]['sy']:
        if s['n'] == nm and (not par or s.get('p') == par):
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
    print(f'{r}  ({f["n"]} lines)')
    for s in f['sy']:
        if only_f and s['k'] not in BLOCK: continue
        ind = '  ' if s.get('p') else ''
        span = f"{s['l']}" if s['e'] == s['l'] else f"{s['l']}-{s['e']}"
        print(f"{ind}{span:>9}  {s['k']:<8} {s['n']}{short_sig(s)}".rstrip())
    for t in f['td']: print(f"{t['l']:>9}  {t['t']:<10} {t['m']}")


def cmd_def(root, a):
    idx = ensure(root); q = a[0]; par, _, nm = q.rpartition('.')
    hits = [(r, s) for r, f in idx['files'].items() for s in f['sy'] if s['n'] == nm and (not par or s.get('p') == par)]
    if not hits: hits = [(r, s) for r, f in idx['files'].items() for s in f['sy'] if nm.lower() in s['n'].lower()][:40]
    if not hits: print('not found'); return
    for r, s in hits: print(fmt(r, s))


def cmd_find(root, a):
    idx = ensure(root); q = a[0].lower(); n = 0
    for r, f in idx['files'].items():
        for s in f['sy']:
            if q in s['n'].lower(): print(fmt(r, s, False)); n += 1
            if n >= 80: print('... (truncated)'); return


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
                if n >= 120: print('... (truncated)'); return
    tscn_rx = re.compile(r'\[connection [^\]]*?(?:method|signal)="' + re.escape(nm) + r'"')
    for p in walk(root, ('.tscn', '.tres')):
        try: src = read(p).split('\n')
        except Exception: continue
        for i, ln in enumerate(src, 1):
            if tscn_rx.search(ln):
                print(f"{rel(root, p)}:{i}  [scene]  {ln.strip()[:130]}"); n += 1
    if not n: print('no references')


def cmd_show(root, a):
    idx = ensure(root); r = resolve_file(root, idx, a[0]); s = find_sym(idx, r, a[1])
    if not s: sys.exit(f'{a[1]} not found in {r}')
    src = read(os.path.join(root, r)).split('\n'); st = s.get('x', {}).get('dec', s['l']) if s.get('x') else s['l']
    for i in range(st, s['e'] + 1): print(f'{i:>5}  {src[i - 1]}')


def cmd_files(root, a):
    idx = ensure(root)
    for r, f in sorted(idx['files'].items()):
        nf = sum(1 for s in f['sy'] if s['k'] in ('func', 'method'))
        print(f"{r}  {f['n']} lines, {nf} functions" + (f", {len(f['td'])} TODO" if f['td'] else ''))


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
    # human-readable copy
    md = ['# Bugs (codemap)\n']
    for x in b['bugs']:
        st = 'FIXED' if x['status'] == 'done' else 'open'
        md.append(f"- **#{x['id']}** [{st}] {x['desc']}")
        for loc in x['at']: md.append(f"  - at: `{loc['file']}` -> `{loc['func']}()`" + (f" - {loc['note']}" if loc.get('note') else ''))
        for n in x['notes']: md.append(f"  - note: {n}")
        if x.get('fix'): md.append(f"  - fix: {x['fix']}")
    open(os.path.join(root, '.codemap', 'BUGS.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')


def get_bug(b, i):
    for x in b['bugs']:
        if x['id'] == int(i): return x
    sys.exit(f'no bug #{i}')


def cmd_bug(root, a):
    if not a: a = ['list']
    sub, a = a[0], a[1:]; b = load_bugs(root); today = time.strftime('%Y-%m-%d')
    if sub == 'add':
        x = {'id': b['next'], 'desc': ' '.join(a), 'status': 'open', 'added': today, 'at': [], 'notes': []}
        b['bugs'].append(x); b['next'] += 1; save_bugs(root, b); print(f"added bug #{x['id']} (no location yet - pin it: codemap bug at {x['id']} FILE FUNC)")
    elif sub == 'list':
        idx = ensure(root); show_all = '--all' in a; n = 0
        for x in b['bugs']:
            if x['status'] == 'done' and not show_all: continue
            n += 1
            print(f"#{x['id']} [{'FIXED' if x['status'] == 'done' else 'open'}] {x['desc']}  ({x['added']})")
            if not x['at']: print('    at: UNKNOWN - needs locating')
            for loc in x['at']:
                r = loc['file']; s = find_sym(idx, r, loc['func']) if r in idx['files'] else None
                where = f"{r}:{s['l']}-{s['e']}" if s else f"{r} (WARNING: {loc['func']} no longer exists - re-check)"
                print(f"    at: {where}  {loc['func']}()" + (f"  - {loc['note']}" if loc.get('note') else ''))
            for nt in x['notes']: print(f'    note: {nt}')
            if x.get('fix'): print(f"    fix: {x['fix']}")
        if not n: print('no open bugs')
    elif sub == 'at':
        if len(a) < 3: sys.exit('usage: codemap bug at ID FILE FUNC [note]')
        idx = ensure(root); x = get_bug(b, a[0]); r = resolve_file(root, idx, a[1]); s = find_sym(idx, r, a[2])
        if not s: sys.exit(f'NOT pinned: {r} has no "{a[2]}". Check: codemap outline {r}')
        fn = (s['p'] + '.' + s['n']) if s.get('p') else s['n']
        x['at'] = [l for l in x['at'] if not (l['file'] == r and l['func'] == fn)]
        x['at'].append({'file': r, 'func': fn, 'note': ' '.join(a[3:])}); save_bugs(root, b)
        print(f"#{x['id']} pinned: {r}:{s['l']}-{s['e']}  {fn}()  OK")
    elif sub == 'note':
        x = get_bug(b, a[0]); x['notes'].append(' '.join(a[1:])); save_bugs(root, b); print('ok')
    elif sub == 'done':
        x = get_bug(b, a[0]); x['status'] = 'done'; x['fix'] = ' '.join(a[1:]) or 'fixed'; x['done'] = today; save_bugs(root, b)
        print(f"#{x['id']} marked as fixed")
    elif sub == 'reopen':
        x = get_bug(b, a[0]); x['status'] = 'open'; save_bugs(root, b); print('ok')
    else:
        sys.exit('bug: add | list [--all] | at ID FILE FUNC [note] | note ID text | done ID [how] | reopen ID')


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
    """PostToolUse: re-index only the edited file, if the project already has .codemap. Never blocks."""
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
    if len(a) < NEED.get(c, 0): sys.exit(f'not enough arguments for {c}\n' + __doc__)
    CMDS[c](root, a)


if __name__ == '__main__':
    main(sys.argv[1:])
