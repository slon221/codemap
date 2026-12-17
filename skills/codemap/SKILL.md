---
name: codemap
description: Line-numbered code map (outline/def/refs/show) for GDScript, Python, JS/TS, C#, Java, Kotlin, Swift, Go, Rust, C/C++, PHP, Lua and Ruby, plus a bug list pinned to functions. Use it BEFORE reading source files so you read only the lines you need. Trigger - /codemap, "where is function X", "who calls X", "what is in this file".
---

# codemap

`codemap` is on PATH. The index lives in `<project>/.codemap/index.json`. The project root is the nearest folder upwards that has `.codemap`, `project.godot` or `.git`.

| Command | Returns |
|---|---|
| `codemap update` | builds or refreshes the index (run once per project) |
| `codemap outline FILE -f` | functions, classes and signals with `start-end` lines (without `-f` also vars, exports and consts) |
| `codemap def NAME` | the definition (`Class.method` works too) |
| `codemap find TEXT` | search in symbol names |
| `codemap refs NAME` | usages: `file:line [enclosing function]  code`, plus Godot `.tscn` signal connections |
| `codemap show FILE FUNC` | only that function's code, with line numbers |
| `codemap files` | files with line and function counts |
| `codemap todo` | TODO / FIXME / BUG / HACK comments with their function |
| `codemap html --open` | browser view: files, outline, search, bugs, TODOs |

A short file name (`inventory.py`) is enough when it is unambiguous. A file that is not indexed yet is indexed on first use.

Order of work:
1. `def` or `outline -f`;
2. `show`, or Read with offset/limit on those lines;
3. edit.

The hook re-indexes the file after every Edit/Write, so line numbers stay current.

Bugs: `codemap bug list | add | at | note | done | reopen` - see the `bug` skill.
