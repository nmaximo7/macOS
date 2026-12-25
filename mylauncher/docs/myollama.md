# myollama.md — your Espanso prompts on your document, with Ollama (`ml myollama`)

## 1. What it does
You keep long prompts as Espanso snippets (`;pmath`, `;pglm`...). `myollama` takes one of them, puts your **document** under it, sends both to the local **Ollama** model and prints the answer as it is produced.

```
ml myollama pmath        # the prompt ;pmath + Temporal/document.md  ->  Ollama  ->  the answer in the terminal
```
Espanso itself is not used: mylauncher only **reads** its files, so the prompts stay written in one place.

## 2. How to use it
| Where | What you type |
|---|---|
| Launcher | `myollama ;pmath` and Enter. Or `myollama pm`: the matching prompts are listed, pick one. A terminal opens and the answer streams there |
| Terminal | `ml myollama pmath` (see the warning about `;` below) |
| List all prompts | `ml myollama --list` |
| See what would be sent, without sending | `ml myollama pmath --show` |
| Another document | `ml myollama pmath --file ~/notes.txt` |
| Another model | `ml myollama pmath --model qwen3.8:27b` |

**The `;` warning.** In a terminal `;` ends a command, so `ml myollama ;pmath` runs `ml myollama` and then tries to run `pmath`. Either leave the `;` out (`ml myollama pmath`, the program adds it) or quote it (`ml myollama ';pmath'`). In the launcher there is no problem.

If you want to type `myollama pmath` exactly like that in a terminal, add this function to your `.zshrc` (or `.zsh_functions`):
```zsh
myollama() { ~/macOS/mylauncher/cli/ml myollama "$@"; }
```

## 3. Where the prompts come from
`myollama.files` (default `prompt.yml` and `prompt2.yml`) are searched below `expander.folder` (your `.../macOS/Espanso/Library/Application Support`, so `.../espanso/match/prompt.yml` and `prompt2.yml`). Each entry with a `trigger` and a plain `replace` text is a prompt:
```yaml
matches:
  - trigger: ";pmath"
    replace: "Explain the following mathematics step by step ..."
```
* A trigger in both files: the first file of `myollama.files` wins.
* An entry that uses Espanso variables (`{{clipboard}}`, forms, shell commands) **cannot be used** here: those need Espanso to be filled in. `ml myollama --list` shows them as `(not usable: ...)` and `ml myollama thatname` says why.
* The cursor marker `$|$` is removed (like in the launcher's snippet search).

## 3b. The answer is saved too
After the answer is complete it is written to `Temporal/document.md` (setting `myollama.response`, Step 20.58: the SAME file as the document, so the next run works on the answer and you can iterate). The text it replaces is first kept in `Temporal/document.previous.md` (**one step back**, replaced at each run: `cp Temporal/document.previous.md Temporal/document.md` goes back; copy a version elsewhere if you want to keep more). `ml prayer create` also writes the prayer in `Temporal/document.md`, and `ml prayer image` with no prompt makes a picture from it. If you stop the command with Ctrl+C nothing is saved. A file that cannot be written gives a warning line; the answer was already on the screen.

## 4. What is sent
```
<the text of the prompt>
<empty line>
<the text of your document>
```
The prompt goes first on purpose: models follow an instruction best when they read it before the text. The model is `myollama.model`, or `ollama.model` when that is empty. If Ollama is not running it is started (`ollama.autostart`), like for `explain`.

**Long documents.** Ollama keeps only the last part of a text that is longer than its context window, and it does not warn you. Raise `myollama.num_ctx` (for example `16384`) when the answer ignores the beginning of the document. `--show` prints the text and its length first. More context uses more memory.

## 5. If something goes wrong
| Message | Meaning and what to do |
|---|---|
| `the document was not found: Temporal/document.md` | create it, or use `--file`, or change `myollama.document` |
| `... is empty` | paste the text in the document first |
| `no prompt ;pxx in prompt.yml, prompt2.yml. Did you mean: ...` | a typo; `--list` shows all |
| `It exists but cannot be used: ...` | that snippet has Espanso variables (section 3) |
| `none of prompt.yml, prompt2.yml was found below ...` | the file names or `expander.folder` are not right |
| `PyYAML is missing` | `.venv/bin/pip install pyyaml` |
| `cannot talk to Ollama` / timeout | `ollama serve`, or raise `ollama.timeout_seconds` (a long document takes minutes) |
| **not tested** | a real run on your Mac with your real `prompt.yml`: I could not see your files; the tests use made-up ones |

## 6. Where the code is
`cli/myprompt.py` (reading, finding, composing), `cmd_myollama` and `myollama_items` in `cli/mylauncher.py`, settings `myollama` in `myconfiguration.json`, tests `tests/test_myollama.py`. Tour: `03-implementation.md` 11.5d4b.
