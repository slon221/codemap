"""codemap - parsers for languages other than GDScript / Python.

Regex-based and dependency-free on purpose: good enough to map definitions to line ranges,
not a full compiler front-end. Brace languages get exact end lines (brace matching on a copy of
the source with strings and comments blanked out); Lua and Ruby use indentation.
"""
import bisect, re

LANGS = {
    '.js': 'js', '.mjs': 'js', '.cjs': 'js', '.jsx': 'js', '.ts': 'js', '.tsx': 'js', '.mts': 'js', '.cts': 'js',
    '.cs': 'cs', '.java': 'java', '.kt': 'kotlin', '.kts': 'kotlin', '.swift': 'swift', '.go': 'go', '.rs': 'rust',
    '.c': 'cpp', '.h': 'cpp', '.cc': 'cpp', '.cpp': 'cpp', '.cxx': 'cpp', '.hpp': 'cpp', '.hh': 'cpp', '.hxx': 'cpp',
    '.php': 'php', '.lua': 'lua', '.rb': 'ruby',
}
CONTAINERS = ('class', 'struct', 'interface', 'enum', 'trait', 'impl', 'namespace', 'module', 'object', 'protocol',
              'extension', 'record', 'type', 'union')
CONTROL = {'if', 'for', 'while', 'switch', 'catch', 'return', 'new', 'else', 'throw', 'await', 'case', 'using', 'lock',
           'foreach', 'sizeof', 'typeof', 'nameof', 'do', 'try', 'yield', 'delete', 'when', 'match', 'loop', 'defer',
           'go', 'select', 'synchronized', 'elif', 'until', 'unless', 'function', 'fn', 'func', 'fun', 'super', 'this'}
MOD = r'(?:(?:public|private|protected|internal|static|virtual|override|abstract|async|sealed|final|synchronized|extern|' \
      r'unsafe|new|partial|open|suspend|inline|mutating|readonly|const|constexpr|explicit|friend|default|native|' \
      r'transient|volatile|operator|infix|tailrec|external|lateinit|data|export|declare|@\w+(?:\([^)]*\))?)\s+)*'

_C = lambda p: re.compile(p)
TAIL = r'\s*\((?:[^;]*|.*\)\s*(?::[^{;]*)?\{.*)$'
PATTERNS = {
    'js': [
        ('class', _C(r'^\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+(?P<n>[\w$]+)')),
        ('interface', _C(r'^\s*(?:export\s+)?(?:declare\s+)?interface\s+(?P<n>\w+)')),
        ('enum', _C(r'^\s*(?:export\s+)?(?:const\s+)?enum\s+(?P<n>\w+)')),
        ('type', _C(r'^\s*(?:export\s+)?type\s+(?P<n>\w+)\s*(?:<[^=]*>)?\s*=')),
        ('namespace', _C(r'^\s*(?:export\s+)?(?:declare\s+)?(?:namespace|module)\s+(?P<n>[\w.]+)\s*\{')),
        ('func', _C(r'^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*(?P<n>[\w$]+)')),
        ('func', _C(r'^\s*(?:export\s+)?(?:const|let|var)\s+(?P<n>[\w$]+)\s*(?::[^=]+)?=\s*(?:async\s+)?'
                    r'(?:function\b|(?:\([^)]*\)|[\w$]+)\s*(?::\s*[^=]+)?=>)')),
        ('method', _C(r'^\s+(?:(?:public|private|protected|static|async|get|set|readonly|override|abstract|declare)\s+)*'
                      r'\*?(?P<n>#?[\w$]+)\s*(?:<[^>]*>)?' + TAIL)),
    ],
    'cs': [
        ('class', _C(r'^\s*' + MOD + r'(?P<k>class|struct|interface|enum|record)\s+(?:class\s+|struct\s+)?(?P<n>\w+)')),
        ('namespace', _C(r'^\s*namespace\s+(?P<n>[\w.]+)')),
        ('method', _C(r'^\s*' + MOD + r'(?:[\w<>\[\],.?()]+\s+)+(?P<n>\w+)\s*(?:<[^>()]*>)?' + TAIL)),
        ('method', _C(r'^\s*' + MOD + r'(?:[\w<>\[\],.?()]+\s+)+(?P<n>\w+)\s*(?:<[^>()]*>)?\s*\(.*\)\s*=>')),
        ('method', _C(r'^\s*(?:(?:public|private|protected|internal|static)\s+)+(?P<n>[A-Z]\w*)' + TAIL)),
    ],
    'kotlin': [
        ('class', _C(r'^\s*' + MOD + r'(?:enum\s+|sealed\s+|data\s+|inner\s+|annotation\s+)*(?P<k>class|interface|object)\s+(?P<n>\w+)')),
        ('func', _C(r'^\s*' + MOD + r'fun\s+(?:<[^>]*>\s*)?(?:[\w.]+\.)?(?P<n>\w+)\s*\(')),
    ],
    'swift': [
        ('class', _C(r'^\s*' + MOD + r'(?:final\s+)?(?P<k>class|struct|enum|protocol|extension|actor)\s+(?P<n>\w+)')),
        ('func', _C(r'^\s*' + MOD + r'(?:class\s+)?func\s+(?P<n>[\w<>=+\-*/!]+)')),
        ('func', _C(r'^\s*' + MOD + r'(?P<n>init|deinit)\s*[?(!{]')),
    ],
    'go': [
        ('class', _C(r'^type\s+(?P<n>\w+)(?:\[[^\]]*\])?\s+(?P<k>struct|interface)\b')),
        ('type', _C(r'^type\s+(?P<n>\w+)\s+(?!struct\b|interface\b)\w')),
        ('func', _C(r'^func\s+(?:\(\s*\w*\s*\*?(?P<p>\w+)(?:\[[^\]]*\])?\s*\)\s*)?(?P<n>\w+)')),
    ],
    'rust': [
        ('class', _C(r'^\s*(?:pub(?:\([^)]*\))?\s+)?(?P<k>struct|enum|trait|union)\s+(?P<n>\w+)')),
        ('impl', _C(r'^\s*(?:unsafe\s+)?impl(?:\s*<[^{]*?>)?\s+(?:(?P<tr>[\w:]+)(?:<[^{]*?>)?\s+for\s+)?(?P<n>[\w:]+)')),
        ('module', _C(r'^\s*(?:pub(?:\([^)]*\))?\s+)?mod\s+(?P<n>\w+)\s*\{')),
        ('func', _C(r'^\s*(?:pub(?:\([^)]*\))?\s+)?(?:const\s+)?(?:async\s+)?(?:unsafe\s+)?(?:extern\s+"[^"]*"\s+)?fn\s+(?P<n>\w+)')),
    ],
    'cpp': [
        ('namespace', _C(r'^\s*namespace\s+(?P<n>[\w:]+)\s*\{?\s*$')),
        ('class', _C(r'^\s*(?:template\s*<.*>\s*)?(?P<k>class|struct|union|enum(?:\s+class)?)\s+(?:\w+\s+)*?(?P<n>\w+)\s*(?:final\s*)?(?::[^;{]*)?\{?\s*$')),
        ('func', _C(r'^\s*(?:template\s*<.*>\s*)?' + MOD + r'(?:[\w:<>,*&\s]+?[\s*&]+)?(?P<n>(?:\w+::)*~?\w+|operator\s*\S+?)' + TAIL)),
    ],
    'php': [
        ('class', _C(r'^\s*(?:abstract\s+|final\s+|readonly\s+)*(?P<k>class|interface|trait|enum)\s+(?P<n>\w+)')),
        ('func', _C(r'^\s*' + MOD + r'function\s+&?(?P<n>\w+)\s*\(')),
    ],
    'lua': [
        ('func', _C(r'^\s*(?:local\s+)?function\s+(?P<n>[\w.:]+)\s*\(')),
        ('func', _C(r'^\s*(?:local\s+)?(?P<n>[\w.:]+)\s*=\s*function\s*\(')),
    ],
    'ruby': [
        ('class', _C(r'^\s*(?P<k>class|module)\s+(?P<n>[\w:]+)')),
        ('func', _C(r'^\s*def\s+(?:self\.)?(?P<n>[\w?!=\[\]<>+\-*/%]+)')),
    ],
}
PATTERNS['java'] = PATTERNS['cs']


def blank(src, lang):
    """same text, but string literals and comments replaced by spaces (newlines kept), so braces/regexes only see code"""
    out = list(src); n = len(src); i = 0
    line_c = {'lua': '--', 'ruby': '#'}.get(lang, '//')
    hash_c = lang == 'php'
    sq_is_str = lang not in ('rust',)
    def wipe(a, b):
        for k in range(a, min(b, n)):
            if out[k] != '\n': out[k] = ' '
    while i < n:
        c = src[i]
        if src.startswith(line_c, i) or (hash_c and c == '#' and not src.startswith('#[', i)):
            j = src.find('\n', i); j = n if j < 0 else j; wipe(i, j); i = j; continue
        if lang not in ('lua', 'ruby') and src.startswith('/*', i):
            j = src.find('*/', i + 2); j = n if j < 0 else j + 2; wipe(i, j); i = j; continue
        if lang == 'lua' and src.startswith('[[', i):
            j = src.find(']]', i + 2); j = n if j < 0 else j + 2; wipe(i, j); i = j; continue
        if c == '"' and src.startswith('"""', i) and lang in ('kotlin', 'swift', 'java', 'cs'):
            j = src.find('"""', i + 3); j = n if j < 0 else j + 3; wipe(i, j); i = j; continue
        if c == '"' or c == "'" or (c == '`' and lang in ('js', 'go')):
            if c == "'" and lang in ('cs', 'java', 'cpp', 'kotlin', 'swift', 'go', 'rust') and not re.match(r"'(\\.[^']*|[^'\\\n])'", src[i:i + 12]):
                i += 1; continue
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == '\\': j += 1
                elif src[j] == '\n' and c != '`': break
                j += 1
            wipe(i + 1, j); i = j + 1; continue
        i += 1
    return ''.join(out)


CONT = ('{', ':', 'where', 'throws', '->', 'const', 'noexcept', 'override', 'final', 'extends', 'implements',
        'requires', '=>', '&&', '||', '.', ',', '?', '=')


def _brace_end(clean, lines_start, line, col):
    """from (line, col) find the first '{' or ';' / '=>'-expression end; return end line (1-based)"""
    pos = lines_start[line - 1] + col; n = len(clean); depth = 0; opened = False; paren = 0
    limit = lines_start[min(len(lines_start) - 1, line + 14)] if not opened else n
    while pos < n:
        ch = clean[pos]
        if not opened:
            if ch == '(': paren += 1
            elif ch == ')': paren -= 1
            elif ch == '{' and paren <= 0: opened = True; depth = 1
            elif ch == ';' and paren <= 0: return bisect.bisect_right(lines_start, pos)
            elif ch == '\n' and paren <= 0:
                rest = clean[pos + 1:pos + 400].lstrip()
                if not rest.startswith(CONT): return bisect.bisect_right(lines_start, pos)
            if not opened and pos > limit: return line
        else:
            if ch == '{': depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0: return bisect.bisect_right(lines_start, pos)
        pos += 1
    return line


OPEN = {'lua': re.compile(r'\b(function|do|then|repeat)\b'), 'ruby': re.compile(r'^\s*(def|class|module|if|unless|while|until|case|begin|for)\b|\bdo\b(\s*\|[^|]*\|)?\s*$')}
CLOSE = {'lua': re.compile(r'\b(end|until)\b'), 'ruby': re.compile(r'^\s*end\b|\bend\s*$')}


def _kw_ends(syms, clines, lang):
    """Lua / Ruby: walk keywords (function/do/then ... end) from the definition line to its matching end"""
    for s in syms:
        depth = 0; end = s['l']
        for j in range(s['l'] - 1, len(clines)):
            ln = clines[j]
            if lang == 'lua':
                ln = re.sub(r'\belseif\b.*?\bthen\b', ' ', ln)   # elseif ... then must not open a new block
                depth += len(OPEN['lua'].findall(ln)) - len(CLOSE['lua'].findall(ln))
            else:
                depth += (1 if OPEN['ruby'].search(ln) else 0) - (1 if CLOSE['ruby'].search(ln) else 0)
            end = j + 1
            if depth <= 0 and j >= s['l'] - 1: break
        s['e'] = end


def parse(src, ext):
    lang = LANGS[ext]; clean = blank(src, lang); lines = src.split('\n'); clines = clean.split('\n')
    starts = [0]
    for ln in clines[:-1]: starts.append(starts[-1] + len(ln) + 1)
    syms = []; braces = lang not in ('lua', 'ruby')
    for i, cl in enumerate(clines, 1):
        if not cl.strip(): continue
        for kind, rx in PATTERNS[lang]:
            m = rx.match(cl)
            if not m: continue
            name = m.group('n')
            if name in CONTROL and (kind == 'method' or lang == 'cpp'): continue
            if kind == 'method' and lang in ('cs', 'java'):
                head = cl[:m.start('n')]
                if '=' in head or re.search(r'\b(return|new|await|throw|else)\b', head): continue
            if kind == 'func' and lang == 'cpp':
                head = cl[:m.start('n')].strip()
                if not head and '::' not in name and not re.match(r'^\s*~?\w+\s*\(.*\)\s*(:|\{|$)', cl): continue
                if '=' in cl[:m.start('n')] or re.search(r'\b(return|else|new|delete|throw)\b', head): continue
            if kind == 'method' and lang == 'js' and (re.match(r'^\s*(?:if|for|while|switch|catch|return)\b', cl) or '=' in cl[:m.start('n')]):
                continue
            k = m.groupdict().get('k') or kind
            k = {'enum class': 'enum', 'record': 'class', 'object': 'class', 'actor': 'class', 'union': 'struct'}.get(k, k)
            parent = m.groupdict().get('p')
            if kind == 'func' and re.match(r'^[\w]+(::|[.:])\w', name):   # Foo::bar, M.foo, Obj:bar
                parent, name = re.split(r'::|[.:]', name)[-2], re.split(r'::|[.:]', name)[-1]
            sig = lines[i - 1].strip()
            if kind in ('func', 'method'):
                sig = re.sub(r'\s*\{\s*$', '', sig)
                if sig.count('(') > sig.count(')'):
                    extra = ' '.join(l.strip() for l in lines[i:i + 8]); sig = (sig + ' ' + extra)[:200]
                    sig = sig[:sig.find('{')] if '{' in sig else sig
            d = {'k': k, 'n': name, 'l': i, 'e': i, 's': re.sub(r'\s+', ' ', sig)[:160]}
            if parent: d['p'] = parent
            if m.groupdict().get('tr'): d['s'] = d['s']
            if braces and (kind in CONTAINERS or k in CONTAINERS or kind in ('func', 'method')):
                d['e'] = _brace_end(clean, starts, i, m.start('n'))
                if k == 'type' and d['e'] == i: pass
            d['_ind'] = len(cl) - len(cl.lstrip())
            syms.append(d); break
    if not braces:
        _kw_ends(syms, clines, lang)
    # parents from enclosing containers; methods named after their container are constructors
    conts = [s for s in syms if s['k'] in CONTAINERS and s['k'] != 'namespace' and s['e'] > s['l']]
    for s in syms:
        if s['k'] in ('func', 'method') and 'p' not in s:
            inner = [c for c in conts if c['l'] < s['l'] <= c['e']]
            if inner: s['p'] = max(inner, key=lambda c: c['l'])['n']
        if s['k'] == 'method' and 'p' not in s and lang == 'js': s['k'] = 'func'
        if s['k'] == 'func' and s.get('p') and lang not in ('go', 'lua'): s['k'] = 'method'
        s.pop('_ind', None)
    # drop js "methods" that are really nested calls inside function bodies
    if lang == 'js':
        funcs = [s for s in syms if s['k'] == 'func' and s['e'] > s['l']]
        funcs += [s for s in syms if s['k'] == 'method' and s['e'] > s['l']]
        cover = [0] * (len(lines) + 2)                     # lines strictly inside some function body
        for f in funcs: cover[f['l'] + 1] += 1; cover[f['e'] + 1] -= 1
        for j in range(1, len(cover)): cover[j] += cover[j - 1]
        syms = [s for s in syms if not (s['k'] in ('func', 'method') and cover[s['l']] > 0)]
    return syms
