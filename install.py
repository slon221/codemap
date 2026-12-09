"""python install.py  - instaluje codemap globalnie dla Claude Code (idempotentnie, mozna puszczac wiele razy).
 1. komenda `codemap` w PATH (folder skryptow Pythona uzytkownika): codemap.cmd (Windows) + codemap (bash)
 2. hook PostToolUse (Edit|Write|MultiEdit) w ~/.claude/settings.json -> indeks sam sie odswieza po edycji
 3. skille ~/.claude/skills/codemap i ~/.claude/skills/bug (/bug)
 4. regula w ~/.claude/CLAUDE.md (miedzy znacznikami <!-- codemap -->)"""
import json, os, shutil, sys, sysconfig, time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'codemap.py').replace('\\', '/')
HOME = os.path.expanduser('~'); CL = os.path.join(HOME, '.claude')
PY = sys.executable.replace('\\', '/')


def shims():
    d = sysconfig.get_path('scripts', os.name + '_user') if os.name == 'nt' else os.path.join(HOME, '.local', 'bin')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'codemap.cmd'), 'w').write(f'@"{PY}" "{TOOL}" %*\n')
    with open(os.path.join(d, 'codemap'), 'w', newline='\n') as f: f.write(f'#!/bin/sh\nexec "{PY}" "{TOOL}" "$@"\n')
    try: os.chmod(os.path.join(d, 'codemap'), 0o755)
    except OSError: pass
    on_path = any(os.path.normcase(os.path.abspath(p)) == os.path.normcase(d) for p in os.environ.get('PATH', '').split(os.pathsep) if p)
    print('komenda codemap ->', d, '' if on_path else '  (UWAGA: tego folderu nie ma w PATH - dodaj go)')


def hook():
    p = os.path.join(CL, 'settings.json')
    s = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    if os.path.exists(p): shutil.copy(p, p + '.bak_codemap')
    cmd = f'"{PY}" "{TOOL}" hook'
    post = s.setdefault('hooks', {}).setdefault('PostToolUse', [])
    for m in post:   # usun stare wpisy codemap
        m['hooks'] = [h for h in m.get('hooks', []) if 'codemap' not in h.get('command', '')]
    post[:] = [m for m in post if m.get('hooks')]
    post.append({'matcher': 'Edit|Write|MultiEdit', 'hooks': [{'type': 'command', 'command': cmd, 'timeout': 10}]})
    json.dump(s, open(p, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    print('hook ->', p)


def skills():
    for name in ('codemap', 'bug'):
        d = os.path.join(CL, 'skills', name); os.makedirs(d, exist_ok=True)
        shutil.copy(os.path.join(HERE, 'skills', name, 'SKILL.md'), os.path.join(d, 'SKILL.md'))
    print('skille ->', os.path.join(CL, 'skills', '{codemap,bug}'))


def rule():
    p = os.path.join(CL, 'CLAUDE.md'); txt = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
    block = open(os.path.join(HERE, 'CLAUDE_RULE.md'), encoding='utf-8').read().strip()
    a, b = '<!-- codemap -->', '<!-- /codemap -->'
    new = f'{a}\n{block}\n{b}'
    if a in txt and b in txt: txt = txt[:txt.index(a)] + new + txt[txt.index(b) + len(b):]
    else: txt = txt.rstrip('\n') + '\n\n' + new + '\n'
    open(p, 'w', encoding='utf-8').write(txt)
    print('regula ->', p)


if __name__ == '__main__':
    shims(); hook(); skills(); rule()
    print('GOTOWE. W projekcie: `codemap update` (tworzy .codemap/), potem dziala samo.')
