# codemap

A code index with line numbers for **GDScript (.gd) and Python (.py)**, plus a list of bugs pinned to functions. It is built for Claude Code: Claude reads only the lines it needs instead of whole files, which uses fewer tokens.

## Installation
```
python install.py
```
This does four things:
- puts the `codemap` command on PATH;
- adds a Claude Code hook that refreshes the index after every edit;
- installs the `/codemap` and `/bug` skills;
- adds a rule to `~/.claude/CLAUDE.md`.

## Usage (in a project)
```
codemap update                 # once per project: creates .codemap/
codemap outline zombie.gd -f   # functions with line ranges
codemap def set_loco           # where it is defined
codemap refs set_loco          # where it is used (file:line [function])
codemap show zombie.gd _ready  # code of one function
codemap todo                   # TODO/FIXME/BUG/HACK comments
codemap html --open            # preview in the browser (files, functions, search, bugs); refreshes on its own
codemap bug add "description"  # new bug
codemap bug at 1 animal.gd _physics_process "what is wrong"   # pin the bug to a function (checks the function exists)
codemap bug list               # open bugs with their current lines
codemap bug done 1 "how it was fixed"
```
In Claude Code, `/bug <description>` records the bug, and Claude finds the place in the code and pins it there.

Folders that are skipped: `.godot`, `addons`, `__pycache__`, `.git`, `venv` and others. Add your own skips in a `.codemapignore` file in the project root (one folder name or path per line).

The `.codemap/bugs.json` and `BUGS.md` files belong in the repo. `index.json` is local.

**Global:** the installer puts the `codemap` command on PATH, the `/codemap` and `/bug` skills in `~/.claude/skills`, the hook in `~/.claude/settings.json` and the rule in `~/.claude/CLAUDE.md`, so it works in every project with `.gd`/`.py` (run `codemap update` once per project).
