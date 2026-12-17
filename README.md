# codemap

**A line-numbered map of your code for AI coding agents.** Instead of reading a whole 1,500-line file to change one function, the agent asks `codemap` where the function is and reads only those lines. Plus a bug list pinned to functions that follows the code when lines move.

- **13 languages:** GDScript, Python, JavaScript/TypeScript, C#, Java, Kotlin, Swift, Go, Rust, C/C++, PHP, Lua, Ruby.
- **Zero dependencies:** one Python 3.8+ file plus a parser module. No tree-sitter, no compiler, no network, no API keys.
- **Always current:** a Claude Code hook re-indexes the file after every edit, so line numbers never go stale.
- **Godot-aware:** signals, `@export`s, `class_name`, and signal connections inside `.tscn` scenes show up in `refs`.
- **Browser view:** one self-contained HTML page with files, outline, search, bugs and TODOs.

### See it without installing anything

| | Online | Offline (after `git clone` or "Download ZIP") |
|---|---|---|
| **Live demo of the viewer**: browse a sample codebase, outline, search, bugs | [slon221.github.io/codemap/demo.html](https://slon221.github.io/codemap/demo.html) | double-click `docs/demo.html` |
| **Benchmark page**: every chart and table below | [slon221.github.io/codemap](https://slon221.github.io/codemap/) | double-click `docs/index.html` |

Both are single self-contained HTML files: no server, no internet, nothing to install.

![functions found per language](docs/chart_accuracy.svg)
![tokens saved per language](docs/chart_tokens_saved.svg)

## Why

An agent without an index does this to edit one function: grep for its name, then read the whole file it is in. On a real project that's thousands of tokens per lookup, most of them for code the agent never needed. codemap makes the lookup:

```
$ codemap def add_item
src/shop/inventory.py:212-238  def add_item(self, item: Item, count: int = 1) -> bool   [Inventory]

$ codemap show inventory.py add_item
212	    def add_item(self, item: Item, count: int = 1) -> bool:
...
238	        return True
```

## Measured, not guessed

Every number here comes from `tests/bench.py`, against a ground truth that isn't codemap itself:

- **GDScript:** the Godot engine itself loads every script of a real project and lists its methods and signals.
- **Python:** CPython's `ast` module, on real third-party library code and a real project.
- **Other languages:** generated files with known answers, small (≈20 lines) and big (15,000+ lines), packed with traps: fake definitions inside strings and comments, one-line bodies, Allman braces, multi-line signatures, char literals with braces, nested lambdas, `elseif`, Ruby `?` methods.

Results contain counts only: no file names and no code from the measured projects. Generated files have short functions, so their savings are higher than in real code; the two real projects are the realistic case.

### Accuracy
<!-- accuracy -->
| Corpus | Ground truth | Files | Lines | Biggest file (lines) | Functions | Found | Missed | False hits | End line right |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GDScript - real project | the Godot engine itself | 137 | 32,394 | 2,183 | 1,658 | 100.0% | 0 | 0 | n/a |
| Python - real library code | CPython ast | 44 | 17,271 | 3,682 | 700 | 100.0% | 0 | 0 | 100.0% |
| Python fallback* - real code | CPython ast | 44 | 17,271 | 3,682 | 700 | 100.0% | 0 | 0 | 100.0% |
| TypeScript/JS - generated | known answers (traps included) | 22 | 46,567 | 23,224 | 11,180 | 100.0% | 0 | 0 | 100.0% |
| C# - generated | known answers (traps included) | 22 | 29,044 | 14,333 | 7,560 | 100.0% | 0 | 0 | 100.0% |
| Java - generated | known answers (traps included) | 22 | 38,059 | 18,867 | 7,560 | 100.0% | 0 | 0 | 100.0% |
| Kotlin - generated | known answers (traps included) | 22 | 32,507 | 16,282 | 7,880 | 100.0% | 0 | 0 | 100.0% |
| Swift - generated | known answers (traps included) | 22 | 29,165 | 14,453 | 7,560 | 100.0% | 0 | 0 | 100.0% |
| Go - generated | known answers (traps included) | 22 | 46,688 | 23,403 | 7,560 | 100.0% | 0 | 0 | 100.0% |
| Rust - generated | known answers (traps included) | 22 | 33,423 | 16,730 | 7,880 | 100.0% | 0 | 0 | 100.0% |
| C/C++ - generated | known answers (traps included) | 22 | 35,956 | 17,722 | 7,880 | 100.0% | 0 | 0 | 100.0% |
| PHP - generated | known answers (traps included) | 22 | 34,930 | 17,269 | 7,880 | 100.0% | 0 | 0 | 100.0% |
| Lua - generated | known answers (traps included) | 22 | 53,728 | 26,665 | 7,560 | 100.0% | 0 | 0 | 100.0% |
| Ruby - generated | known answers (traps included) | 22 | 42,008 | 20,803 | 7,560 | 100.0% | 0 | 0 | 100.0% |
<!-- /accuracy -->

\* The fallback parser runs only on Python files that do not parse, e.g. a syntax error mid-edit.

### Tokens and speed
<!-- cost -->
| Project | Files | Lines | Functions | Tokens: usual way | Tokens: codemap | Saved | Outline vs whole file | Full index build |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GDScript (real project) | 143 | 34,066 | 1,770 | 10,803,348 | 549,476 | **95%** | 89% less | 0.45 s |
| Python (real project) | 77 | 21,113 | 1,212 | 10,811,386 | 1,183,469 | **89%** | 96% less | 1.08 s |
| TypeScript/JS (generated) | 15 | 3,483 | 810 | 1,285,572 | 34,761 | **97%** | 47% less | 0.09 s |
| C# (generated) | 15 | 2,290 | 540 | 664,659 | 24,548 | **96%** | 56% less | 0.09 s |
| Java (generated) | 15 | 2,799 | 540 | 647,253 | 23,703 | **96%** | 53% less | 0.09 s |
| Kotlin (generated) | 15 | 2,574 | 585 | 648,126 | 23,433 | **96%** | 49% less | 0.07 s |
| Swift (generated) | 15 | 2,242 | 540 | 514,285 | 21,031 | **96%** | 42% less | 0.06 s |
| Go (generated) | 15 | 3,555 | 540 | 610,928 | 22,599 | **96%** | 54% less | 0.06 s |
| Rust (generated) | 15 | 2,679 | 585 | 696,315 | 25,608 | **96%** | 43% less | 0.08 s |
| C/C++ (generated) | 15 | 2,887 | 585 | 698,392 | 22,111 | **97%** | 56% less | 0.12 s |
| PHP (generated) | 15 | 2,707 | 585 | 716,528 | 25,391 | **96%** | 53% less | 0.09 s |
| Lua (generated) | 15 | 3,954 | 540 | 756,369 | 25,162 | **97%** | 72% less | 0.06 s |
| Ruby (generated) | 15 | 3,117 | 540 | 547,471 | 19,765 | **96%** | 59% less | 0.07 s |
<!-- /cost -->

![tokens per function](docs/chart_tokens_function.svg)
![tokens per file](docs/chart_tokens_file.svg)
![speed](docs/chart_speed.svg)

**Speed:** a lookup is a fresh Python process, so it costs about as much as one `grep`. Both are instant next to an AI reply. The win is tokens, and tokens are what you pay for and what fills the context window.

## How it compares

| | codemap | grep + read the file | ctags / universal-ctags | LSP (language server) | knowledge-graph tools |
|---|---|---|---|---|---|
| Install | Python only | nothing | a binary per OS | one server per language | Python + often an LLM/API key |
| Function **start and end** lines | yes | no | start only (end with extra flags, some languages) | yes | varies |
| `show` one function's code | yes | no | no | no (agent has to read the range) | no |
| Usages with the enclosing function | yes | lines only | no | yes | relations, not lines |
| Stays current after every edit | hook, automatic | n/a | manual re-run | yes, while running | rebuild |
| GDScript + Godot scene signals | yes | text only | no | Godot editor must run | no |
| Bugs pinned to functions | yes | no | no | no | no |
| Output made for an agent's context | short `file:start-end  signature` | raw | tab-separated tags file | JSON-RPC | graph queries |

codemap isn't a compiler. It uses fast, careful regexes (plus `ast` for Python), so it can't resolve overloads or types the way an LSP does. In return it runs anywhere, in milliseconds, with nothing to set up.

## Install

```
git clone https://github.com/slon221/codemap
cd codemap
python install.py
```

This does four things, and is safe to run again:
1. puts the `codemap` command on PATH (your Python user scripts folder);
2. adds a Claude Code `PostToolUse` hook that re-indexes a file after Edit/Write;
3. installs the `/codemap` and `/bug` skills into `~/.claude/skills`;
4. adds a short rule to `~/.claude/CLAUDE.md` telling Claude to use codemap before reading files.

`python install.py --uninstall` removes all four. Your projects' `.codemap` folders are left alone.

Not using Claude Code? `python codemap.py ...` works on its own as a CLI.

## Usage

```
codemap update                     # once per project: creates .codemap/
codemap outline inventory.py -f    # functions/classes with start-end lines (-f: skip vars)
codemap def add_item               # where it is defined (Class.method works too)
codemap find item                  # search symbol names
codemap refs add_item              # usages: file:line [enclosing function] code, plus .tscn connections
codemap show inventory.py add_item  # one function's code, with line numbers
codemap files                      # files with line and function counts
codemap todo                       # TODO / FIXME / BUG / HACK with their function
codemap html --open                # the browser view (refreshes itself)
```

### Bugs pinned to code

```
codemap bug add "cancelled order can still be charged"
codemap bug at 1 orders.py Order.cancel "pending charge is not cleared"
codemap bug list                   # open bugs with their CURRENT lines, even after edits
codemap bug done 1 "clear pending charge in cancel()"
```

In Claude Code, `/bug <description>` records the bug, and Claude finds and pins the place itself. Bugs live in `.codemap/bugs.json`, with a readable copy in `.codemap/BUGS.md`; commit both. `index.json` is local and ignored.

### Skipped folders

`.git`, `.godot`, `addons`, `node_modules`, `venv`, `__pycache__`, `build`, `dist`, `target`, `bin`, `obj`, `vendor`, `Library`, `.next`, `Pods` and similar. Add your own skips in `.codemapignore`, one folder name or path per line.

## Tests

```
python -m unittest discover tests                     # parser regression tests
python tests/bench.py --help                          # the benchmark (bring your own code)
python tests/make_charts.py                           # charts + docs pages from tests/results.json
```

## License

MIT
