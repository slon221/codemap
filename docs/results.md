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
