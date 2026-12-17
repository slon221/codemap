---
name: bug
description: Record a bug to fix later and pin it to its place in the code (file + function) with codemap. Trigger - /bug <description>, "add a bug", "note this for later", "list bugs".
---

# /bug - a note about a bug to fix

The argument is the user's bug description. **Don't fix it now** unless the user asks. The job is to record it and find where the fix will go.

1. No argument, or `list`: show `codemap bug list` and stop.
2. Record it: `codemap bug add "<the user's description>"`. Remember the ID.
3. Locate it cheaply:
   - `codemap find` / `codemap def` on the key words;
   - `codemap refs` on a suspicious function;
   - `codemap show FILE FUNC` for 1-3 candidates.
   Don't read whole files.
4. Pin each likely place: `codemap bug at ID FILE FUNC "short: what looks wrong here"`.
   - The command checks that the function exists. If it prints "NOT pinned", fix the name.
   - You can pin several places.
5. If the location is uncertain, add `codemap bug note ID "hypothesis / what to check"`.
6. Answer the user briefly: `#ID saved` and the place or places as `file:lines function()`, with one sentence on why.

Other actions:
- fixed: `codemap bug done ID "how"`;
- reopen: `codemap bug reopen ID`;
- all bugs, including fixed: `codemap bug list --all`.

Bugs are kept in `.codemap/bugs.json`, with a readable copy in `.codemap/BUGS.md`. Both belong in the repo.
