# llm.md — the AI commands: Ollama (local) and OpenRouter (hosted)

For you (to use and change), for me (Claude, in a future session) and for anyone who reads the code later.
Companion files: `settings.md` (every setting), `use_gui.md` 4.12 and `use_cli.md` (the commands), `images.md` (pictures), `secrets.md` (the Keychain).
Version of this text: mylauncher 0.19.48 (Step 20.45).

## 1. The three jobs and their two engines

| Job | What you get | Local engine (Ollama) | Hosted engine (OpenRouter) |
|---|---|---|---|
| **explain** | a beginner explanation of a concept | `explain <topic>` · `ml explain <topic>` | `explain_openrouter <topic>` · `ml explain-openrouter <topic>` |
| **deep study** | intuition, analogies, examples, *why* it works | `deep_study <topic>` · `ml deep-study <topic>` | `deep_study_openrouter <topic>` · `ml deep-study-openrouter <topic>` |
| **describe image** | a detailed description of a picture (no file = your newest screenshot) | `describe_image [file]` · `ml describe-image [file]` | `describe_image_openrouter [file]` · `ml describe-image-openrouter [file]` |

The two engines share **the same prompts** (section 4), the same terminal window, the same way of writing the answer **while it is produced**, the same memory of described pictures (section 6) and the same exit codes (0 fine, 1 a problem with one line on stderr, never a traceback). What changes is *who answers*:

| | Ollama | OpenRouter |
|---|---|---|
| Where the model runs | on **your Mac** | on OpenRouter's side (**your text and pictures leave the Mac**) |
| Cost | free (your electricity) | `openrouter/free`: free; a fixed paid model: billed by OpenRouter |
| Needs | the Ollama app/server and the model downloaded | internet, an OpenRouter account, an API key in the Keychain |
| Speed | depends on your Mac (a 27b model: seconds to minutes) | usually fast; **free models can be busy** (the command asks again, section 5) |
| The model | `ollama.model` (`qwen3.8:27b`), pictures: `ollama.vision_model` | `openrouter.model` (`openrouter/free`), pictures: `openrouter.vision_model` |
| Code | `cli/myassistant.py` | `cli/myopenrouter.py` |

Use Ollama for private things; use OpenRouter when the local model is too slow or too weak, or when your Mac is busy. `find_image`, `copy_image_topic`, the daily briefing and the gospel tools still use **Ollama only**.

## 2. Using them: the launcher (GUI) and the terminal (CLI)

**The launcher window (Command+D).** Type the word, a space and what you want. One row appears; **Enter** opens a terminal that runs the matching `ml` command and writes the answer as it is produced (the row's second line says which model will answer).

```
explain quantum entanglement                 -> Ollama
explain_openrouter quantum entanglement      -> OpenRouter           (also: explain-openrouter ...)
deep_study entropy                           -> Ollama
deep_study_openrouter entropy                -> OpenRouter
describe_image ~/Pictures/a.png              -> Ollama               (no file: your newest screenshot)
describe_image_openrouter ~/Pictures/a.png   -> OpenRouter           (no file: your newest screenshot)
```
Typing only `explain_openrouter` shows a hint row. `help explain_openrouter` shows the help page of the command.

**The terminal.**
```
ml explain quantum entanglement             ml explain-openrouter quantum entanglement
ml deep-study entropy                       ml deep-study-openrouter entropy
ml describe-image ~/Pictures/a.png          ml describe-image-openrouter ~/Pictures/a.png
ml describe-image [--refresh]               ml describe-image-openrouter [--refresh]
```
The underscore spellings (`ml explain_openrouter ...`) work too. Quote nothing for the topic (all words after the command are the topic). `--refresh` asks the model again even if the picture already has a description (section 6).

**What you see (OpenRouter):**
```
☁️ explain (OpenRouter): entropy   (model openrouter/free)

Entropy is ...                              <- written while it arrives

— 12 s  ·  answered by vendor/some-model:free
```
`openrouter/free` is a *router*: OpenRouter picks a free model each time, so the line "answered by" tells you which one it was.

## 3. Setting up the APIs

### 3.1 Ollama (local), once
1. `brew install ollama` (the Brewfile does it) and start it (the app, or `ollama serve`; `ollama.autostart` starts it for you).
2. Download the models: `ollama pull qwen3.8:27b` (text) and, for pictures, a model that reads images (`ollama.vision_model`; empty = the same model, which must then read images).
3. Check: `ollama list` shows them; `curl -s http://127.0.0.1:11434` answers `Ollama is running`.
Settings are in the `ollama` section (section 7.1). A model that is not installed gives the exact `ollama pull ...` line to run.

### 3.2 OpenRouter (hosted), once
1. Create an account at <https://openrouter.ai> and an **API key** (Settings → Keys). Free models need no credits; paid models need credits on the account.
2. **Save the key in the Keychain** (the prompt hides what you type; nothing goes into a file or your shell history):
   ```
   ml secret-set OPENROUTER_API_KEY
   ```
   (`python3 openrouter.py --set-key` writes the **same** Keychain item, service `justtothepoint-toolkit`, account `OPENROUTER_API_KEY`.) macOS may ask once to let Python use the Keychain: choose *Always Allow*.
3. Fallback for a server (no Keychain): the environment variable `OPENROUTER_API_KEY`. Order of lookup: Keychain first, then the variable.
4. Check: `ml secret` lists the **name** `OPENROUTER_API_KEY` (never the value); then `ml explain-openrouter test`.
5. Replace a key: run `ml secret-set OPENROUTER_API_KEY` again. Remove it: `python3 openrouter.py --delete-key`, or Keychain Access → search `justtothepoint-toolkit`.
The key is only ever sent in the `Authorization` header to `https://openrouter.ai/api/v1/chat/completions`; it is not printed, logged or written in any message (a test checks it).

**Why mylauncher does not import `openrouter.py`:** that file lives in another project and needs the packages `requests` and `keyring`; mylauncher's own rule is "self-contained, standard library only", so `myopenrouter.py` talks to OpenRouter with `urllib` and reads the Keychain with the macOS `security` command. The behaviour (key lookup order, error texts, retry of busy free models, removal of `<think>` blocks) follows `openrouter.py`.

### 3.3 Picture models
A picture goes inside the request (base64). Formats: **Ollama** png, jpg, jpeg, webp, gif, bmp; **OpenRouter** png, jpg, jpeg, webp, gif. For a HEIC: `sips -s format png file.heic --out file.png`. With OpenRouter the model must **read images**: `openrouter/free` chooses a free model that does (its documentation says it filters free models by what the request needs, such as image understanding), but a free model may be busy or have strict limits; for a fixed choice set `openrouter.vision_model` to a vision model of the OpenRouter models page.

## 4. The prompts (what the model is asked)

All the texts are in **`conf/prompts.json`** (in the launcher: `edit prompts`). Nothing is hidden in the code, and **both engines read the same file**:

| Entry | Used by | Notes |
|---|---|---|
| `explain` | `explain`, `explain_openrouter` | must contain `{topic}`, replaced by what you typed |
| `deep_study` | `deep_study`, `deep_study_openrouter` | must contain `{topic}` |
| `describe_image` | `describe_image`, `describe_image_openrouter` | no placeholder; the picture is attached |
| `caption_image`, `find_image`, `daily_briefing`, `gospel_*` ... | other tools (Ollama) | not used by the three jobs |

A prompt is one text **or a list of lines** (joined with newlines: easier to read). A key that starts with `_` (like `_help`) is a note for yourself. The prompt travels as **one user message** (OpenRouter: `{"role": "user", "content": ...}`; for a picture the content is a list: the text and the image). If you want the hosted engine to have its own wording, set `openrouter.prompts_file` to another file name (next to `myconfiguration.json`); empty = the same file as `ollama.prompts_file`. After editing, nothing needs restarting. `ml about` and `merge_conf.py` keep your wording (only prompts you do not have are added).

## 5. What happens when something goes wrong

| You see | Meaning | What to do |
|---|---|---|
| `No OpenRouter key found. Save it once ... ml secret-set OPENROUTER_API_KEY` | no key in the Keychain or the environment | section 3.2 |
| `HTTP 401` / `403` + "is the API key valid?" | wrong or revoked key | `ml secret-set OPENROUTER_API_KEY` |
| `HTTP 402` + "no credits" | the chosen model is paid and the account has no credits | add credits, or `openrouter.model = "openrouter/free"` |
| `HTTP 429`, `5xx`, an empty answer, an error inside the stream | the free model is busy | **automatic**: `(... trying again in 3 s, 1/2)`, then 6 s ... up to `openrouter.retries`; then the error is shown |
| `Could not reach openrouter.ai` | no internet | check the connection |
| `did not answer within N s` | slow model | raise `openrouter.timeout_seconds` |
| `OpenRouter reads .png, ...` | unsupported picture type | convert it (section 3.3) |
| Ollama: `the model ... is not installed` | not pulled | the line `ollama pull ...` it prints |
| Ollama: `not running` | server off | it starts `ollama serve` itself when `ollama.autostart` is true |

A failed command exits with code 1 and one line on stderr. Wrong key and no credits are **never** retried (asking again fails the same way). Once text has started to appear, a failure is shown instead of retried (the screen would repeat itself).

## 6. The memory of described pictures

`describe_image` and `describe_image_openrouter` write the description in a **`README.md` inside the picture's folder** (`ollama.readme_file`), one line per picture, with the model that wrote it. The next time you ask for the same, **unchanged** picture, the saved text is shown at once and **no model is asked** (the screen says so). `--refresh` asks again. The README remembers **who** described the picture (`qwen3.8:27b` or `openrouter:<model>`): a description by the other engine is not taken for yours, so switching engine asks again. A `<think>...</think>` block is removed before the description is saved.

## 7. The settings (`conf/myconfiguration.json`)

### 7.1 `ollama`
| Key | Default | Meaning |
|---|---|---|
| `command` | `ollama` | the program |
| `host` | `http://127.0.0.1:11434` | the server |
| `model` | `qwen3.8:27b` | text model |
| `vision_model` | `""` | picture model (empty = `model`) |
| `think` | `false` | `null` = do not send the option |
| `keep_alive` | `10m` | how long the model stays in memory |
| `timeout_seconds` | `600` | wait for the answer |
| `autostart` | `true` | start `ollama serve` when it is down |
| `prompts_file` | `prompts.json` | the prompts (next to the configuration) |
| `readme_file` | `README.md` | the memory file in a scanned folder |

### 7.2 `openrouter`
| Key | Default | Meaning |
|---|---|---|
| `model` | `openrouter/free` | OpenRouter model id. `openrouter/free` = OpenRouter picks a free model. A fixed one: `vendor/model` (paid) or `vendor/model:free` |
| `vision_model` | `""` | for `describe_image_openrouter` (empty = `model`) |
| `timeout_seconds` | `300` | wait for the answer (at least 5) |
| `max_tokens` | `0` | cap on the answer; `0` = the model's default |
| `temperature` | `0.7` | 0 precise ... 2 creative; `null` = not sent |
| `retries` | `2` | how many times a busy model is asked again (0 to 10) |
| `prompts_file` | `""` | empty = same file as `ollama.prompts_file` |
| `keychain_service` | `justtothepoint-toolkit` | where the key is |
| `keychain_user` | `OPENROUTER_API_KEY` | the Keychain account |

There is **no key field** on purpose: the key is never in a configuration file. A wrong value is refused at start with its name (for example `openrouter.temperature must be a number between 0 and 2`).

`create-image` has its own OpenRouter settings (`create_image.openrouter_model`, paid per picture) and uses the **same Keychain key**.

## 8. Where it is in the code (for the next session)
- `cli/myassistant.py`: the Ollama engine (`load_prompts`, `build_prompt`, `payload`, `stream`, `ask`), also the prompts loader that both engines use.
- `cli/myopenrouter.py`: the OpenRouter engine (`get_key`, `payload`, `image_part`, `stream`, `attempt`, `ask`). Streaming format: server-sent events (`: ...` comment lines skipped, `data: {json}`, `data: [DONE]`; text in `choices[0].delta.content`; an `error` object in the middle counts as an error although HTTP said 200).
- `cli/mylauncher.py`: `tool_items` (the rows), `cmd_*_openrouter`, the parser entries, `TOOL_WORDS`. `cli/mycatalog.py`: the `help` pages.
- Tests: `tests/test_openrouter.py` (fake server, no network), `tests/test_step12.py` (Ollama).

## 9. Honest limits
Written and tested without a real OpenRouter account: the request format, the streaming format and the error texts follow OpenRouter's documentation and your `openrouter.py`, and the tests use a fake server. The **first real run** on your Mac is the real test: `ml explain-openrouter test`, then `ml describe-image-openrouter ~/Pictures/some.png`. If a free model refuses pictures or a name changed, `openrouter.model` / `openrouter.vision_model` is the one setting to change; send me the error line.
