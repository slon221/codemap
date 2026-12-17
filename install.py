"""python install.py [--uninstall]  - sets codemap up for Claude Code (safe to run again).
 1. `codemap` command on PATH (your user scripts folder): codemap.cmd (Windows) + codemap (sh)
 2. PostToolUse hook (Edit|Write|MultiEdit) in ~/.claude/settings.json -> the index refreshes after every edit
 3. skills ~/.claude/skills/codemap and ~/.claude/skills/bug (/bug)
 4. a rule in ~/.claude/CLAUDE.md (between <!-- codemap --> markers)
--uninstall removes all four (your projects' .codemap folders are left alone)."""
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
    print('command codemap ->', d, '' if on_path else '  (WARNING: this folder is not on PATH - add it)')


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
    print('skills ->', os.path.join(CL, 'skills', '{codemap,bug}'))


def rule():
    p = os.path.join(CL, 'CLAUDE.md'); txt = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
    block = open(os.path.join(HERE, 'CLAUDE_RULE.md'), encoding='utf-8').read().strip()
    a, b = '<!-- codemap -->', '<!-- /codemap -->'
    new = f'{a}\n{block}\n{b}'
    if a in txt and b in txt: txt = txt[:txt.index(a)] + new + txt[txt.index(b) + len(b):]
    else: txt = txt.rstrip('\n') + '\n\n' + new + '\n'
    open(p, 'w', encoding='utf-8').write(txt)
    print('rule ->', p)


def uninstall():
    d = sysconfig.get_path('scripts', os.name + '_user') if os.name == 'nt' else os.path.join(HOME, '.local', 'bin')
    for f in ('codemap.cmd', 'codemap'):
        try: os.remove(os.path.join(d, f))
        except OSError: pass
    p = os.path.join(CL, 'settings.json')
    if os.path.exists(p):
        s = json.load(open(p, encoding='utf-8')); post = s.get('hooks', {}).get('PostToolUse', [])
        for m in post: m['hooks'] = [h for h in m.get('hooks', []) if 'codemap' not in h.get('command', '')]
        if 'hooks' in s and 'PostToolUse' in s['hooks']: s['hooks']['PostToolUse'] = [m for m in post if m.get('hooks')]
        json.dump(s, open(p, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    for name in ('codemap', 'bug'): shutil.rmtree(os.path.join(CL, 'skills', name), ignore_errors=True)
    p = os.path.join(CL, 'CLAUDE.md'); a, b = '<!-- codemap -->', '<!-- /codemap -->'
    if os.path.exists(p):
        t = open(p, encoding='utf-8').read()
        if a in t and b in t: open(p, 'w', encoding='utf-8').write((t[:t.index(a)].rstrip('\n') + '\n' + t[t.index(b) + len(b):].lstrip('\n')).strip('\n') + '\n')
    print('codemap uninstalled (command, hook, skills, rule).')


if __name__ == '__main__':
    if '--uninstall' in sys.argv: uninstall()
    else:
        shims(); hook(); skills(); rule()
        print('DONE. In a project run `codemap update` once (creates .codemap/); after that it stays current by itself.')
