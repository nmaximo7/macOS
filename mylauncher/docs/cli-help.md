# cli-help.md — the manual of every `ml` command (`ml COMMAND -h`) (Step 20.64)

Written for a novice. Version: mylauncher 0.19.67 (Step 20.64). Code: `cli/myclihelp.py` (the machinery) and `cli/mymanual_*.py` (the texts).

## What you get
* `ml -h` lists every command grouped by topic.
* `ml COMMAND -h` (for example `ml prayer -h`, `ml check-website -h`) prints that command's full manual: what it does and why, **every option explained in detail**, under each option the line **Launcher window:** (what to type in the launcher for the same thing, or "terminal only"), then EXAMPLES, EXIT CODES, WHAT IT READS WRITES OR STARTS, WHAT IT NEEDS and READ NEXT.
* An incomplete or wrong command line (`ml prayer`, `ml check-website --nope`) no longer prints one line: it prints the error, "Nothing was done", and the same manual, with exit code 2.
* `ml help COMMAND` is different: it is the launcher's help (words and their terminal twins).

## Reading tip
The manual is long on purpose. Page through it: `ml check-website -h | less` (press `q` to leave), or search it: `ml check-website -h | grep -A4 squirrel`.

## Keeping it true
The texts are data (`cli/mymanual_*.py`, one `register(...)` per command). `tests/test_clihelp.py` stops the build when: a command or option has no explanation or no launcher line; a text explains an option that no longer exists; an example does not parse; a document named under READ NEXT does not exist. To add an option: add it in `make_parser`, then write its `args` and `gui` text.

## Honest limits
Exit codes and "what it touches" were written from the code and the existing documents; where I was not sure I said less rather than more. If a manual says something wrong, tell me the command and I will fix the text.
