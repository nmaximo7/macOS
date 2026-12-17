# images.md — how the pictures are made (technical)

For you (a software engineer), for me (Claude, in a future session) and for future references. Version: mylauncher 0.16.0.
Companion file: `prayer.md`. When you want to change a model, an API or a size, bring this file and the documentation of the
new model/API into the conversation: everything below says where each thing lives.

## 1. The commands

| Command | What it does | Entry in code |
|---|---|---|
| `ml create-image PROMPT [FOLDER]` (launcher: `create image PROMPT [FOLDER]`) | one picture from a prompt | `cmd_create_image` → `myimage.generate` → `myimage.make` |
| `ml daily-gospel-image` (launcher: `daily_gospel_image`) | theme name + prompt from the reading (Ollama), then N pictures named after the theme | `cmd_daily_gospel_image` → `mygospel.make_images` → `myimage.make` ×N |
| `ml daily-gospel` (no options) | once a day: the guided prayer, then the pictures (as above), `DATE-gospel-prayer.md` / `.json` / `.html` rewritten with them; skipped if already made (`--refresh`); `--no-images` skips the pictures | `cmd_daily_gospel` → `mygospel.make_images(note=False)` |
| `ml describe-image FILE`, `find-image`, `copy-image-topic` | the reverse direction: pictures → text (vision model), cached in a README.md | `myassistant.ask`, `find_images`, `myreadme` |

Backend override on any of them: `--backend mflux|ollama|openrouter`, model override for create-image: `--model`.

## 2. The pipeline of `daily_gospel_image`

```
get_gospel()                         feed -> {title, date, reading, link}                  mygospel.py
write_prompt()                       Ollama text model; prompt gospel_image               mygospel.py
   answer:  NAME: Jesus_Good_Shepherd
            PROMPT: A cinematic wide shot ...
parse_image_reply()  -> (theme, prompt)   labels optional; theme sanitised by safe_name()
for n in 1..image_count:
   myimage.make(prompt, folder, name=f"{theme}_{n}", seed=int(now)%100000+n, fmt, quality)
      via_mflux():  runs  <mflux_command> <mflux_args> --seed S --prompt P --output <folder>/<theme>_<n>.png
         -> crop():    sips --cropToHeightWidth 1080 1920 file.png     (1920x1088 -> 1920x1080, centred)
      convert():    sips -s format jpeg -s formatOptions 95 file.png --out file.jpg ; delete the PNG only if the JPEG exists
note file:  DATE-<theme>.md  (title, link, prompt, file names)
```
Files end up as `~/Pictures/daily-gospel/Jesus_Good_Shepherd_1.jpg`, `_2`, `_3` (+ `2026-11-22-Jesus_Good_Shepherd.md`).
If a name exists, `unique_path()` appends `_2`, `_3` … (nothing is ever overwritten).

Why one prompt and three different pictures: the **seed** changes (`int(now) % 100000 + n`); the same prompt with another seed gives
a different composition. With the other backends the variation comes from the service itself.

Why 1920×1088 and a crop: image models need width/height divisible by 16 (or 32). 1080 is not (1080/16 = 67.5), 1088 is. So the model draws
1920×1088 and `sips` cuts 4 px at the top and bottom (`create_image.crop_size`).

## 3. Files, functions (what each one does)

### `cli/myimage.py` — the image generator (all backends)
| Function | Purpose |
|---|---|
| `split_folder(text, default)` | `"a fox ~/Pictures/x"` → `("a fox", "~/Pictures/x")`: the last word is the folder if it starts with `/`, `~`, `./`, `../` |
| `slug(prompt)` | file-name part from a prompt (`a-red-fox`) |
| `unique_path(folder, name, suffix)` | first free `name.suffix`, `name_2.suffix`… |
| `get_key(runner, service, user, env)` | OpenRouter key: Keychain (`security find-generic-password -s … -a … -w`), else env `OPENROUTER_API_KEY`; never printed |
| `error_message(HTTPError)` | readable text for an HTTP error (401/402/429 hints), never contains the key |
| `via_mflux(config, prompt, folder, runner, now, name, seed)` | **default backend**: runs the mflux CLI of your venv; checks that the file exists; calls `crop()` |
| `crop(config, path, runner)` | `sips --cropToHeightWidth H W` when `create_image.crop_size` is set |
| `via_openrouter(...)` | `POST https://openrouter.ai/api/v1/images` `{model, prompt, n:1}`; saves `data[i].b64_json` |
| `via_ollama(...)` | `ollama run MODEL PROMPT` inside the folder; the new image files that appear are the result (experimental; it did not work for you) |
| `convert(path, fmt, quality, runner)` | PNG → JPEG with `sips`; keeps the PNG on any problem |
| `make(config, prompt, folder, runner, opener, now, backend, model, name, seed, fmt, quality)` | **the one function everything calls**: dispatch to a backend, then `convert` → `(paths, backend)` |
| `generate(config, text, runner, …)` | `create-image`: splits the folder off the text, calls `make` |
| `ImageError` | every expected problem, with a message for a human |

### `cli/mygospel.py` (image part)
`clean_prompt`, `safe_name(text)` (→ `Jesus_Good_Shepherd`; also splits `JesusGoodShepherd`), `parse_image_reply(text, title)` (labels `NAME:`/`PROMPT:`
optional, `**bold**` tolerated; without a name the title of the reading is used), `write_prompt(...)` (the Ollama call), `make_images(...)` (the loop above + note file).

### Others
* `cli/mylauncher.py`: `cmd_create_image`, `cmd_daily_gospel_image`, `_live_runner` (in a terminal the model's progress bar is shown instead of captured), parser entries `create-image`, `daily-gospel-image`, `daily-gospel`.
* `cli/myactions.py`: launcher actions `daily_gospel_image` (terminal running `ml daily-gospel-image`); `create image` is a launcher "tool word" (`tool_items`, `normalize_query`) that runs `ml create-image`.
* `cli/myconfig.py`: validation and defaults of the sections `create_image` and `gospel`.
* `cli/myreadme.py`, `cli/myassistant.py`: describing pictures (README memory); not needed to *make* pictures.
* `tests/test_step14.py`: classes `CreateImage`, `Gospel` (fake runner/opener: no model, no network, no Mac needed).

## 4. Configuration

Section `create_image` in `conf/myconfiguration.json`:

| Key | Default | Meaning |
|---|---|---|
| `backend` | `mflux` | `mflux` (local, free), `openrouter` (paid), `ollama` (experimental) |
| `mflux_command` | `~/macOS/myPython/.venv/bin/mflux-generate-flux2` | the mflux program (one per model family, see §5) |
| `mflux_args` | `--model flux2-klein-base-9b --quantize 8 --low-ram --steps 50 --guidance 3.5 --width 1920 --height 1088` | list of words put before `--seed/--prompt/--output` |
| `crop_size` | `1920x1080` | final size cut with `sips`; empty `""` = no cut |
| `openrouter_model` | `bytedance-seed/seedream-4.5` | model id for the OpenRouter backend |
| `ollama_model` | `x/z-image-turbo` | for the ollama backend |
| `folder` | `~/Pictures/mylauncher` | where `create image` saves when you give no folder |
| `open_after` | true | open the picture (or the folder for the gospel) when done |
| `timeout_seconds` | 1800 | only the OpenRouter HTTP request uses it (mflux has no time limit) |
| `keychain_service`, `keychain_user` | `justtothepoint-toolkit`, `OPENROUTER_API_KEY` | where your `openrouter.py` keeps the key |

Section `gospel` (picture part): `image_count` (2 since Step 20.58), `image_folder`, `image_format` (`jpg`|`png`), `image_quality` (1–100, JPEG).
Prompt: `gospel_image` in `conf/prompts.json` (placeholders `{title}`, `{reading}`).

## 5. How to…

**Use another mflux model** (no code change). mflux has one command per family. Change `mflux_command` and `mflux_args`:
* FLUX.2 Klein (now): `mflux-generate-flux2 --model flux2-klein-base-9b …` — the repository is gated: accept its licence on huggingface.co and run `hf auth login` once.
* Z-Image-Turbo (fast, no licence): `mflux-generate-z-image-turbo` with `["--steps","9","--width","1920","--height","1088","-q","8"]`.
* FLUX.1 schnell/dev: `mflux-generate` with `--model schnell` (gated too).
Check the flags with `<command> --help`; the wrapper adds only `--seed`, `--prompt`, `--output`. If the model's CLI names them differently, change `via_mflux` (3 lines).

**Improve quality:** more `--steps` (base models: 30–60; *Turbo/schnell* models are distilled for 4–9 steps and gain nothing from more), `--guidance` (base models), drop `--quantize 8` (more memory, a little better), use the 9B base instead of a distilled model, improve the prompt (`gospel_image`). Efficiency is not an issue, but memory is: if the Mac swaps, keep `--low-ram` and 8-bit.

**Improve resolution:** set `--width/--height` in `mflux_args` (multiples of 16) and the matching `crop_size`. Example 4K: `--width 3840 --height 2176`, `crop_size "3840x2160"`. Time and memory grow with the pixel count. Alternative: generate 1920×1088 and upscale later with another tool (not implemented).

**Other aspect ratio (e.g. 4:5 or 1:1):** change both numbers and `crop_size`; the prompt line "wide cinematic shot, 16:9" in `gospel_image` should change too.

**PNG instead of JPEG:** `gospel.image_format: "png"` (no conversion). For `create image` the output stays PNG (call `make(..., fmt="jpg")` to change).

**Add a new backend (e.g. a new API).** Five places:
1. `myimage.py`: write `via_myservice(config, prompt, folder, runner, opener, now) -> list[Path]` (write bytes to `unique_path(folder, name, suffix)`, raise `ImageError` with a human message, never include secrets). Use `opener=urllib.request.urlopen` for HTTP (tests replace it) and `get_key()` for keys.
2. `myimage.make()`: add `elif backend == "myservice": paths = via_myservice(...)`.
3. `myconfig.py`: allow the name in the `create_image.backend` check, add its settings (model, endpoint) to the dataclass and to the validation.
4. `mylauncher.py`: add the name to `choices=[...]` of the three parsers (`create-image`, `daily-gospel`, `daily-gospel-image`).
5. Tests (`tests/test_step14.py`, class `CreateImage`): fake `opener` returning a JSON with a base64 PNG; see `test_openrouter_saves_the_picture...`.
Also add the defaults to `defaults/myconfiguration.json` so `merge_conf.py` gives them to your conf.

**Change the OpenRouter model:** `create_image.openrouter_model`. The endpoint is `/api/v1/images` with `{"model","prompt","n"}` and the answer `data[].b64_json` (+ `media_type`). If a model needs other fields (size, aspect ratio, quality), add them to the `body` dict in `via_openrouter`. The key: `python3 openrouter.py --set-key` (same Keychain entry).

**Change how the theme is named:** edit the `gospel_image` prompt (the NAME line) or `safe_name`. File pattern is in `make_images`: `f"{theme}_{number}"`.

**Variations on demand:** `--count N`; seeds are `int(now)%100000 + n`. To pin a seed, add `--seed` to `mflux_args` and drop the automatic one (`via_mflux` appends its own, last one wins in most CLIs—check).

## 6. Testing and debugging

* Everything external is injected: `runner` (programs: mflux, sips, security, open), `opener` (HTTP), `fetcher` (feed). Tests: `python3 -m unittest discover -s tests` (no Mac, no model).
* Try the generator alone: `ml create-image a lighthouse at dawn /tmp/pics --no-open`.
* Try the prompt alone: `ml daily-gospel-image --prompt-only`.
* Run mflux by hand to see its real error: `~/macOS/myPython/.venv/bin/mflux-generate-flux2 --help`.
* `ml about` shows the version; `~/Library/Logs/mylauncher*` has the app log.

## 7. Known limits / not verified on your Mac

* The mflux flags above come from your snippet and from memory of the mflux CLI; if one is rejected, the error text is shown. Size 1920×1088 with FLUX.2 Klein is unverified.
* `sips` crop/convert are standard macOS, but unverified here.
* The model's NAME line may be missing or odd: then the title of the reading names the files (`Saturday_Of_Week_33_1.jpg`).
* `via_ollama` (image models in Ollama) is experimental and did not work on your machine.
* There is no content check of the generated pictures; judge them by eye. Religious imagery depends on the model's training; refine the prompt (clothing, setting, "no halos", etc.).
