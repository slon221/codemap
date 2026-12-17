"""tests/results.json -> docs/*.svg charts (for README) + docs/index.html (benchmark page) + docs/demo.html (live viewer demo)

python tests/make_charts.py
"""
import html, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); DOCS = os.path.join(ROOT, 'docs')
sys.path.insert(0, ROOT)
os.makedirs(DOCS, exist_ok=True)
R = json.load(open(os.path.join(HERE, 'results.json'), encoding='utf-8'))

# validated reference palette, light mode (static images use one mode): slot 1 = codemap, slot 2 = the usual way
C_CM, C_NORM = '#257de0', '#f47230'
SURF, INK, INK2, GRID = '#ffffff', '#191919', '#666666', '#e6e6e6'
FONT = "font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif'"


def esc(s): return html.escape(str(s))


def hbars(title, subtitle, groups, unit, fname, fmt=lambda v: f'{v:,.0f}', vmax_fixed=None):
    """groups: [(label, [(series_name, value, color), ...])] - horizontal grouped bars, one shared axis from 0"""
    multi = max(len(g[1]) for g in groups) > 1
    W = 780; left = 210; right = 120; bar = 18; gap_in = 2; gap_grp = 22 if multi else 8; top = 86 if multi else 72
    n_bars = sum(len(g[1]) for g in groups)
    H = top + n_bars * (bar + gap_in) + len(groups) * gap_grp + 40
    raw = max(v for _, ss in groups for _, v, _ in ss) or 1
    mag = 10 ** len(str(int(raw))) / 10
    step = next(m * mag for m in (0.25, 0.5, 1, 2, 2.5, 5, 10) if m * mag * 4 >= raw)
    vmax = vmax_fixed or step * 4                            # nice round axis ticks
    x = lambda v: left + (W - left - right) * v / vmax
    o = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}' {FONT}>",
         f"<rect width='{W}' height='{H}' fill='{SURF}' rx='10'/>",
         f"<text x='24' y='34' font-size='18' font-weight='650' fill='{INK}'>{esc(title)}</text>",
         f"<text x='24' y='56' font-size='13' fill='{INK2}'>{esc(subtitle)}</text>"]
    names = []
    for _, ss in groups:
        for nme, _, col in ss:
            if (nme, col) not in names: names.append((nme, col))
    lx = 24
    for nme, col in (names if multi else []):                # legend only for >= 2 series
        o.append(f"<rect x='{lx}' y='66' width='12' height='12' rx='3' fill='{col}'/><text x='{lx + 18}' y='76' font-size='12.5' fill='{INK}'>{esc(nme)}</text>")
        lx += 30 + 7.2 * len(nme)
    for k in range(5):                                       # recessive grid
        gx = left + (W - left - right) * k / 4
        o.append(f"<line x1='{gx:.1f}' x2='{gx:.1f}' y1='{top - 6}' y2='{H - 30}' stroke='{GRID}' stroke-width='1'/>")
        o.append(f"<text x='{gx:.1f}' y='{H - 12}' font-size='11' fill='{INK2}' text-anchor='middle'>{esc(fmt(vmax * k / 4))}</text>")
    y = top
    for label, ss in groups:
        gh = len(ss) * (bar + gap_in) - gap_in
        o.append(f"<text x='{left - 12}' y='{y + gh / 2 + 4:.1f}' font-size='13' fill='{INK}' text-anchor='end'>{esc(label)}</text>")
        for nme, v, col in ss:
            w = max(2.0, x(v) - left); r = min(4, w / 2)
            # 4px rounded data-end, square at the baseline
            o.append(f"<path d='M{left},{y} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{bar - 2 * r} a{r},{r} 0 0 1 -{r},{r} h-{w - r:.1f} z' fill='{col}'>"
                     f"<title>{esc(label)} - {esc(nme)}: {esc(fmt(v))} {esc(unit)}</title></path>")
            o.append(f"<text x='{left + w + 6:.1f}' y='{y + bar - 5}' font-size='12' fill='{INK}'>{esc(fmt(v))} {esc(unit)}</text>")
            y += bar + gap_in
        y += gap_grp
    o.append(f"<line x1='{left}' x2='{left}' y1='{top - 6}' y2='{H - 30}' stroke='{INK2}' stroke-width='1'/>")
    o.append('</svg>')
    open(os.path.join(DOCS, fname), 'w', encoding='utf-8').write('\n'.join(o))
    return fname


def pct(a, b): return 100.0 * a / b if b else None


# ------------------------------------------------------------------ data -> rows
acc = []   # (corpus, truth source, files, lines, MB, funcs, found%, missed, false+, ends%)
def row(name, src, s):
    acc.append((name, src, s['files'], s['lines'], s['bytes'] / 1e6, s['truth'], pct(s['found'], s['truth']), s['missed'], s['false_pos'],
                pct(s['end_ok'], s['end_checked']), s['max_lines']))
if R.get('gdscript'): row('GDScript - real project', 'the Godot engine itself', R['gdscript'])
if R.get('python'):
    row('Python - real library code', 'CPython ast', R['python']['main'])
    row('Python fallback* - real code', 'CPython ast', R['python']['regex_fallback'])
for lang, r in R.get('synthetic', {}).items():
    s = {k: r['small'][k] + r['big'][k] for k in r['small'] if isinstance(r['small'][k], (int, float))}
    s['max_lines'] = max(r['small']['max_lines'], r['big']['max_lines'])
    row(lang + ' - generated', 'known answers (traps included)', s)

cost = R.get('cost', {})
labels = {'project_1': 'GDScript (real project)', 'project_2': 'Python (real project)'}
allcost = [(labels.get(k, k), c) for k, c in cost.items()] + [(f'{l} (generated)', c) for l, c in R.get('cost_synth', {}).items()]
tok_groups, saved_groups, out_groups, speed_groups = [], [], [], []
for lab, c in allcost:
    n = max(1, c['functions']); nf = max(1, c['files'])
    tok_groups.append((lab, [('codemap: def + show', c['codemap_chars'] / 4 / n, C_CM), ('usual: grep + read whole file', c['normal_chars'] / 4 / n, C_NORM)]))
    saved_groups.append((lab, [('saved', 100 - pct(c['codemap_chars'], c['normal_chars']), C_CM)]))
    out_groups.append((lab, [('outline', 100 - pct(c['outline_codemap_chars'], c['outline_normal_chars']), C_CM)]))
    speed_groups.append((lab, [('codemap (python process)', c['codemap_ms_per_lookup'], C_CM), ('usual (grep + read)', c['normal_ms_per_lookup'], C_NORM)]))
acc_groups = [(name.replace(' - ', ' (').replace('*', '') + ')' if ' - ' in name else name, [('found', fp, C_CM)]) for name, src, f, l, mb, t, fp, mi, fa, ep, ml in acc]

P = lambda v: f'{v:.1f}%'
charts = []
charts.append(hbars('Functions found, per language', 'share of real functions codemap finds; 0 false hits in every row (table below)', acc_groups, '', 'chart_accuracy.svg', fmt=P, vmax_fixed=100))
if allcost:
    charts.append(hbars('Tokens saved to find and read ONE function', 'codemap def + show vs. grep + reading the whole file, every function in each project', saved_groups, '', 'chart_tokens_saved.svg', fmt=P, vmax_fixed=100))
    charts.append(hbars('Tokens per function lookup', 'average per function (tokens ~ characters / 4). Generated files have short functions, real projects are the realistic case', tok_groups, 'tokens', 'chart_tokens_function.svg'))
    charts.append(hbars('Tokens saved to learn what is in ONE file', 'codemap outline -f vs. reading the whole file', out_groups, '', 'chart_tokens_file.svg', fmt=P, vmax_fixed=100))
    charts.append(hbars('Wall time of one lookup', 'milliseconds on one PC. codemap starts a Python process each call; the win is tokens, not ms', speed_groups, 'ms', 'chart_speed.svg'))


# ------------------------------------------------------------------ markdown snippets for the README
def md_table():
    L = ['| Corpus | Ground truth | Files | Lines | Biggest file (lines) | Functions | Found | Missed | False hits | End line right |',
         '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name, src, f, l, mb, t, fp, mi, fa, ep, ml in acc:
        L.append(f"| {name} | {src} | {f:,} | {l:,} | {ml:,} | {t:,} | {fp:.1f}% | {mi} | {fa} | {'n/a' if ep is None else f'{ep:.1f}%'} |")
    return '\n'.join(L)


def md_cost():
    L = ['| Project | Files | Lines | Functions | Tokens: usual way | Tokens: codemap | Saved | Outline vs whole file | Full index build |',
         '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for lab, c in allcost:
        L.append(f"| {lab} | {c['files']} | {c['lines']:,} | {c['functions']:,} | {c['normal_chars'] // 4:,} | {c['codemap_chars'] // 4:,} | "
                 f"**{100 - pct(c['codemap_chars'], c['normal_chars']):.0f}%** | {100 - pct(c['outline_codemap_chars'], c['outline_normal_chars']):.0f}% less | {c['full_index_seconds']:.2f} s |")
    return '\n'.join(L)


open(os.path.join(DOCS, 'results.md'), 'w', encoding='utf-8').write(md_table() + '\n\n' + md_cost() + '\n')
rd = os.path.join(ROOT, 'README.md'); t = open(rd, encoding='utf-8').read()
for tag, body in (('accuracy', md_table()), ('cost', md_cost())):
    a, b = f'<!-- {tag} -->', f'<!-- /{tag} -->'
    if a in t and b in t: t = t[:t.index(a) + len(a)] + '\n' + body + '\n' + t[t.index(b):]
open(rd, 'w', encoding='utf-8').write(t)


# ------------------------------------------------------------------ demo viewer (codemap's own html on public sample code)
import codemap, codemap_html
demo_root = ROOT
idx = {'files': {}}
for p in codemap.walk(ROOT):
    r = codemap.rel(ROOT, p)
    if r.startswith(('tests/', 'docs/')) and not r.startswith('tests/samples/'): continue
    idx['files'][r] = codemap.parse_file(p)
bugs = {'bugs': [
    {'id': 1, 'desc': 'Cancelled order can still be charged', 'status': 'open', 'added': R['date'],
     'at': [{'file': 'tests/samples/Sample.cs', 'func': 'Order.Update', 'note': 'Cancel() runs but the pending charge is not cleared'}], 'notes': ['repro: cancel during checkout']},
    {'id': 2, 'desc': 'Rust char literals with braces broke end lines', 'status': 'done', 'added': R['date'], 'fix': 'char literals are blanked like strings',
     'at': [{'file': 'codemap_langs.py', 'func': 'blank', 'note': ''}], 'notes': []}]}
dp = codemap_html.write(ROOT, idx, bugs, out=os.path.join(DOCS, 'demo.html'))

# ------------------------------------------------------------------ benchmark page (docs/index.html, GitHub Pages)
def html_table(md):
    rows = [r.strip('|').split('|') for r in md.split('\n') if r.startswith('|') and not r.startswith('|---')]
    head, body = rows[0], rows[1:]
    t = '<table><thead><tr>' + ''.join(f'<th>{esc(h.strip())}</th>' for h in head) + '</tr></thead><tbody>'
    for r in body: t += '<tr>' + ''.join(f'<td>{esc(c.strip()).replace("**", "")}</td>' for c in r) + '</tr>'
    return t + '</tbody></table>'

page = f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>codemap - benchmark</title><style>
:root{{--bg:#f6f7f9;--card:#fff;--tx:#191919;--mut:#666;--line:#e3e6ea;--acc:{C_CM}}}
@media (prefers-color-scheme:dark){{:root{{--bg:#111316;--card:#1b1e23;--tx:#efefef;--mut:#9c9c9c;--line:#2b3038;--acc:#338ced}}}}
body{{margin:0;background:var(--bg);color:var(--tx);font:15px/1.55 -apple-system,Segoe UI,Helvetica,Arial,sans-serif}}
.w{{max-width:980px;margin:0 auto;padding:40px 22px 80px}}h1{{font-size:30px;margin:0}}h1 b{{color:var(--acc)}}
.lead{{color:var(--mut);font-size:16px;margin:6px 0 26px}}a{{color:var(--acc)}}
.btn{{display:inline-block;background:var(--acc);color:#fff;text-decoration:none;padding:10px 18px;border-radius:9px;font-weight:600;margin:0 10px 26px 0}}
.btn.alt{{background:transparent;color:var(--acc);border:1px solid var(--acc)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:22px;overflow-x:auto}}
.card svg{{max-width:100%;height:auto;display:block;border-radius:10px}}
table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{padding:7px 9px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}
th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){{text-align:left}}th{{color:var(--mut);font-weight:600}}
.note{{color:var(--mut);font-size:13px}}
</style></head><body><div class=w>
<h1><b>codemap</b> benchmark</h1>
<div class=lead>How well does it find functions, and how many tokens does it save an AI coding agent? Every number below is from <code>tests/bench.py</code> ({esc(R['date'])}). Results contain only counts - no file names, no code.</div>
<a class=btn href="demo.html">Open the live demo viewer</a><a class="btn alt" href="https://github.com/slon221/codemap">Repository</a>
{''.join('<div class=card>' + open(os.path.join(DOCS, c), encoding='utf-8').read().replace("width='780'", "width='100%'", 1) + '</div>' for c in charts)}
<div class=card><h3 style="margin-top:0">Accuracy</h3>{html_table(md_table())}
<p class=note>* The fallback parser is only used for Python files that do not parse (syntax errors mid-edit). Generated files mix strings and comments full of fake definitions, one-line bodies, Allman braces, multi-line signatures, char literals with braces and nested lambdas.</p></div>
<div class=card><h3 style="margin-top:0">Tokens and speed</h3>{html_table(md_cost())}
<p class=note>"Usual way" = grep for the definition, then read the whole file (what an agent does without an index). "codemap" = <code>def</code> + <code>show</code> (only that function's lines). Tokens are estimated as characters / 4 for both sides.</p></div>
</div></body></html>"""
open(os.path.join(DOCS, 'index.html'), 'w', encoding='utf-8').write(page)
print('charts:', charts, '| demo:', dp, '| page: docs/index.html | table: docs/results.md')
