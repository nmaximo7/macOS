# prayer.md — the daily prayer: how it is made (`daily_gospel`) and how you review it (`ml prayer`)

For you (to edit and extend), for me (Claude, in a future session) and for anyone who reads the code later.
Companion file: `images.md` (the pictures). Version of this text: mylauncher 0.16.0.

## 0. `ml prayer`: review and change the prayer BEFORE it is posted (Step 20.46)

**Why it exists.** `ml daily-gospel` makes the prayer and two pictures (`gospel.image_count`, was three before Step 20.58) without asking you anything, and `daily-gospel-post` / `daily-gospel-facebook`
publish exactly that. Sometimes a sentence or a picture is not good enough. `ml prayer` puts a **review step** in the middle: you correct the text, you
try other pictures, and only then you post. Nothing the program made is ever deleted or overwritten by this step.

### 0.00 Step 20.60: who makes what (read this first)

* **Only `prayer create` makes things**: the prayer, the pictures and the revised document. It does it once a day: run again, it reuses what exists (use `--refresh` to start over; the old files are MOVED, never deleted).
* **`prayer website` and `prayer facebook` NEVER make anything.** Before, they silently made the whole prayer and the pictures again when a piece was missing, which was slow and unwanted. Now, if the prayer, the pictures or the revised document of today are missing, they stop at once with `error: ... is not there, and ml prayer website never makes anything. Run ml prayer create first`, and they change nothing.
* **Pictures have their own launcher word, `create image`**, no longer the `prayer` family: `create image` (no prompt) makes ONE picture from the text of `Temporal/document.md`; `create image your prompt` makes one from your words. The file goes to `create_image.folder` (not the prayer folder): to use it in the prayer, copy it to the prayer folder and change the picture line of the revised document to its name (section 0.2). The launcher no longer shows `prayer image`; the older terminal command `ml prayer image` still works (it names pictures `..._NewVersion` inside the prayer folder and lists them in the report), described below.

The four commands (in the launcher type `prayer`: only create, website, facebook; in a terminal `ml prayer ...`):

| Command | What it does | Asks first? |
|---|---|---|
| `prayer create` | Makes today's prayer and pictures (it calls `ml daily-gospel`), then your **revised document**, opens it in VS Code, copies the text to the clipboard and shows the image prompt | no |
| `ml prayer image "prompt"` (older, terminal only) | Makes ONE new picture from your prompt, named `THEME_1NewVersion.jpg`, then `_2NewVersion`, `_3NewVersion`... at each call. Nothing old is touched | no |
| `prayer website` | Builds the Hugo post from **your revised document** and uploads it and the pictures it names | yes (launcher) |
| `prayer facebook` | Puts **your revised text** in the clipboard; the browser pastes it and attaches the pictures it names; you press Post | no |

The old favorites `prayer_website` and `prayer_facebook` are gone: they are now `prayer website` and `prayer facebook`. (`python merge_conf.py`
removes the old rows from your `conf/favorites.json` when you never edited them.)

### 0.0 Step 20.58: two pictures, and `Temporal/document.md` to iterate on

* **Two pictures, not three.** `gospel.image_count` is now **2** (`merge_conf.py` takes the new value over your old 3). They are placed after the reading and after the reflection, and posted on the website and on Facebook. Want three again: set `gospel.image_count` to 3 in `conf/myconfiguration.json` (and run `ml prayer create --refresh`).
* **`prayer create` writes `Temporal/document.md`**: the whole revised prayer **as text** (date, opening, the Gospel reading as a quote, the reflection questions `🕯️ For reflection:`, the Lord's Prayer, the closing, the sources; no picture lines). It is the same text as the clipboard. Whatever was in `Temporal/document.md` before is kept in `Temporal/document.previous.md` (one step back, replaced at the next run). The file name is the setting `myollama.document`.
* **`ml myollama TRIGGER` iterates on it**: the answer of Ollama is written to `Temporal/document.md` too (setting `myollama.response`, now the same file), so the next `ml myollama` works on the answer, and so on. Again the text that was replaced goes to `Temporal/document.previous.md`: you can always go ONE step back (`cp Temporal/document.previous.md Temporal/document.md`). The old `~/documentResponse.txt` is no longer written.
* **`prayer image` with no prompt** makes ONE picture from the text of `Temporal/document.md` itself: pictures lines, Markdown signs and the sources line are removed, spaces are joined, and the first 1500 characters are used (a picture model reads about 500 tokens; the rest would be ignored). A prompt typed after the command always wins. In the launcher: `prayer image` shows "One new picture from Temporal/document.md (no prompt)". Honest note: a long prose text makes a weaker picture than a short English description; the typed prompt is still the better way when you care.
* **Careful:** `prayer create` replaces `Temporal/document.md`. If you are iterating with `myollama`, copy what you want to keep first (the previous text is kept only one step).

### 0.1 The revised document: the one file that decides

`prayer create` writes, once, `~/Pictures/daily-gospel/2026-12-08-prayer-revised.md`: a copy of the generated prayer. **From then on it is yours.**
No command overwrites it (run `prayer create` again and it says *ALREADY THERE: your changes are kept*). The two posting commands read **this file and nothing else**:

* **The text** is whatever the file says now. Edit it as much as you like in VS Code.
* **The pictures** are the lines like `![The_Hymn_On_Mount_Zion_1.jpg](The_Hymn_On_Mount_Zion_1.jpg)`. The program posts the pictures **named in those lines**, in that order. Change the name in a line to use another picture; delete the line to leave a picture out.
* Facebook gets the text **without** the picture lines (the pictures are attached by the browser). The website post gets the text **with** the picture lines, their addresses changed to your site (`/prayer/images/NAME.jpg`).
* The title and description of the website post still come from the model once (kept in `DATE-gospel.json`; `prayer website --new-title` asks again). They are written from the reading, not from your edits.

### 0.2 `prayer create` step by step

1. If today's prayer or pictures are not complete, it runs `ml daily-gospel` first (30 minutes the first time; instant if it was already made).
2. Writes `DATE-prayer-revised.md` if it does not exist.
3. Copies the text (no picture lines) to the clipboard, so you can paste it anywhere (`pbcopy`).
4. Opens the document in your editor (`edit.editor`, VS Code by default). `--no-edit` skips this.
5. Prints: the theme, **the prompt that made the pictures**, every picture with its folder and name, and what to do next. Opens the pictures folder in Finder (`--no-open` skips this).

`prayer create --refresh` makes everything again from scratch, but first it **moves** the day's files and pictures to `~/Pictures/daily-gospel/old/DATE-HHMMSS/`. (The old `daily-gospel --refresh` deletes the old pictures; this one does not.)

### 0.3 `prayer image "prompt"` step by step

**One prompt, one picture, one command** (Step 20.47: three prompts in one line were too much to type). Run it as many times as you like:

```
ml prayer image "a lamb on a green hill at dawn, oil painting"
ml prayer image a dove over the water, soft light          (quotes are optional)
```
In the launcher: `prayer image a lamb on a green hill at dawn, oil painting` and Enter.

* A good prompt describes the picture in English: subject, place, light, style. Start from the prompt that `prayer create` printed.
* **Names:** the originals are `The_Hymn_On_Mount_Zion_1.jpg`, `_2`, `_3`. The new ones count up at every call: the first `prayer image` of the day makes `The_Hymn_On_Mount_Zion_1NewVersion.jpg`, the second `_2NewVersion`, the third `_3NewVersion`, the fourth `_4NewVersion`... Nothing is ever replaced, and you can make more than three.
* The number is only a counter (it does NOT mean "replaces picture 1"): you decide which picture each new one replaces, in the document (0.4).
* Each picture takes minutes (the same model as `daily-gospel`, `create_image.backend`). If it fails, the error is shown and nothing changes.
* The data is kept in `DATE-gospel.json` (`image_versions`, `image_version_prompts`: which prompt made which file); the list below shows the prompt next to each new picture.

The command ends with a list like this, so you always know what is where:

```
📁 The pictures are in:  /Users/you/Pictures/daily-gospel

ORIGINAL pictures (made by `prayer create`, never deleted):
   ✔ USED  The_Hymn_On_Mount_Zion_1.jpg
   ✔ USED  The_Hymn_On_Mount_Zion_2.jpg
   ✔ USED  The_Hymn_On_Mount_Zion_3.jpg

NEW VERSIONS (made by `prayer image`, never replace anything):
     —     The_Hymn_On_Mount_Zion_1NewVersion.jpg   ← "a lamb on a green hill at dawn, oil painting"
     —     The_Hymn_On_Mount_Zion_2NewVersion.jpg   ← "a dove over the water, soft light"
```
**✔ USED** means the revised document names that picture right now, so `prayer website` and `prayer facebook` would post it. After `prayer image` the three originals are still the used ones: **you decide**.

### 0.4 Choosing a picture (by hand, on purpose)

1. Look at the pictures in Finder (the folder opens by itself).
2. In `DATE-prayer-revised.md` change the name in the line of the picture you want to replace:
   `![The_Hymn_On_Mount_Zion_1.jpg](The_Hymn_On_Mount_Zion_1.jpg)` becomes `![The_Hymn_On_Mount_Zion_1NewVersion.jpg](The_Hymn_On_Mount_Zion_1NewVersion.jpg)`. The first name between `[ ]` is only a caption; the name between `( )` is what counts.
3. Save. Run `prayer website` and/or `prayer facebook`. They start by printing `using DATE-prayer-revised.md and these pictures: ...`: check that line.

### 0.5 A whole review, from start to finish

```
prayer create                  # 1. wait; VS Code opens the text, Finder the pictures
                               # 2. edit the text, save
create image ...               # 3. (launcher) only if a picture is not good: one new picture; copy it to the prayer folder
                               # 4. edit the picture lines of the document (the ones you replace), save
prayer website                 # 5. it asks first; then the post and pictures go to the server
prayer facebook                # 6. the browser pastes; you press Post
```
If you are happy with the first version, skip 2-4: `prayer create` then `prayer website` posts the generated prayer as it is. If you run `prayer website` or `prayer facebook` with no revised document yet, it makes one from the generated prayer and posts that (it tells you so).

### 0.6 If something goes wrong

| Message | Meaning and what to do |
|---|---|
| `there is no prayer for today yet. Run ml prayer create first` | `prayer image` needs today's prayer (it takes the theme from it) |
| `the document names pictures that are not in ...: X.jpg` | a picture line has a typo or the file moved: fix the name in the document |
| `... names no picture` | you deleted every picture line; website needs at least one |
| `error: ...` (after `prayer image`) | the image model failed (see `images.md`); nothing changed; run the same command again |
| the editor did not open | `edit.editor` (section `edit`) names the program; the path of the document is printed anyway |

Undo: nothing to undo. To go back to the generated text, rename the revised document (for example to `...-prayer-revised-old.md`) and run `prayer create`.

---

## 1. What you get (`daily_gospel`, the generator behind `prayer create`)

```
ml daily-gospel              everything, ONCE A DAY: prayer + pictures, saved as DATE-gospel-prayer.md / .json / .html
ml daily-gospel              (again the same day) shows the saved prayer at once: no feed, no model, no pictures
ml daily-gospel --refresh    makes today's prayer and pictures again
ml daily-gospel --no-images  the prayer only (pictures take minutes each; a later run makes only the missing pictures)
ml daily-gospel --open       also opens the page in the browser
ml daily-gospel --plain      only the reading of the feed (no model, no files; the first version of the command)
ml daily-gospel --json       the data as JSON
```
In the launcher: type `daily_gospel` and press Enter.
* If today's prayer AND pictures already exist: your browser opens the page `DATE-gospel-prayer.html` (the end result: the prayer with the
  pictures), immediately. (`browser.command` is used if you set it: a new tab in Zen.)
* Otherwise a terminal window runs `ml daily-gospel` (about 30 minutes with FLUX.2 Klein) and opens the page when it finishes.

The files, in `gospel.image_folder` (`~/Pictures/daily-gospel`), named by day: `2026-11-23-gospel-prayer.md` (the result), `2026-11-23-gospel.json`
(all the data: date line, opening, reading, reflection, closing, theme, image prompt, image paths, sources) and `2026-11-23-gospel-prayer.html`
(the same prayer as a web page; the pictures are in the same folder).

The order of the Markdown (the labels A, B, C... of your message are NOT printed):

```
📅 Monday, November 23, 2026. Saint Clement I, Pope and Martyr.      date + saint: library litcal-roman
🙏 opening prayer                                                    model + conf/opening_prayers.md
📖 Book of Revelation 14,1-3.4b-5.   > the reading, blockquoted       the feed, word for word
![Theme_1.jpg](Theme_1.jpg)                                          picture 1
🕯️ For reflection: 1. 2. 3.                                          model
![Theme_2.jpg](Theme_2.jpg)                                          picture 2
**The Lord's Prayer**  Our Father, who art in heaven ...             fixed text (LORDS_PRAYER in myprayer.py)
🙏 closing prayer                                                    model + conf/closing_prayers.md
![Theme_3.jpg](Theme_3.jpg)                                          picture 3
🔗 Sources: [the reading](feed link) · [JustToThePoint, Abide In Me](...) · [Be Still Prayer](...) · [Pray As You Go](...) · [Vatican News, Word of the Day](...)
```
The saint comes from `pip install litcal-roman` in the launcher's venv (`~/macOS/mylauncher/.venv/bin/pip install litcal-roman`). Without it the
date line shows the date only. The sources are `gospel.sources` in the configuration.

Rule of the design: **only the prayers and the questions come from the model. Scripture is never generated.** If the model is
down, you still get date, title, reading and link, plus a line in parentheses saying which parts are missing and why (the next run tries again).

## 2. How it works (one run)

```
cmd_daily_gospel                       cli/mylauncher.py
  ├─ myprayer.load_day(folder, day)    today's .json?  prayer_done() and images_done()?  -> nothing to make: print the .md
  ├─ mygospel.get_gospel(config)       cli/mygospel.py   GET the Evangelizo RSS -> parse() -> {title,date,reading,link}
  ├─ myprayer.compose(...)             cli/myprayer.py   three questions to Ollama, in this order:
  │     1. "opening"     prompt gospel_opening     + {prayers} = all prayers of opening_prayers.md joined with ---
  │     2. "reflection"  prompt gospel_reflection
  │     3. "closing"     prompt gospel_closing     + {prayers} = all prayers of closing_prayers.md
  ├─ myprayer.date_line(today, liturgical_name(today))     "📅 Monday, November 23, 2026. Saint ..."
  ├─ myprayer.save_day(...)            writes .md (render), .json, .html (render_html); both draw from blocks(g)
  ├─ mygospel.make_images(...)         the pictures (images.md); then save_day() again with the pictures
  └─ myprayer.open_page(html)          the finished page in the browser
launcher: myactions.daily_gospel       files complete -> open_page(html);  else terminal with `ml daily-gospel`
```
`blocks(g)` is the ONE place that decides the order (date, opening, reading, picture 1, reflection, picture 2, Lord's Prayer, closing,
picture 3, sources); change the order there and Markdown and web page both change.
Each question is an independent call to `POST {ollama.host}/api/generate` (`myassistant.generate`), with the model
`ollama.model` (today `qwen3.8:27b`). The model answers, the answer is cleaned (`strip_answer`: no `<think>` block, no code
fences, no outer quotes) and stored in the result dictionary. A failure in one step (model down, empty answer, missing file)
adds a sentence to `result["notes"]` and the other steps still run.
"Done for today" means: opening, closing and reflection present, no notes (no failure), and `image_count` picture files that exist.

## 3. The files you edit

| File | What it is |
|---|---|
| `conf/opening_prayers.md` | list of opening prayers, separated by a line that contains only `---` |
| `conf/closing_prayers.md` | the same for closing prayers |
| `conf/prompts.json` | the instructions to the model: `gospel_opening`, `gospel_closing`, `gospel_reflection` (and `gospel_image`, see images.md) |
| `conf/myconfiguration.json` section `gospel` | feed address, folders, file names of the two lists |

### Prayer lists (`---`)

```
🙏 Thank You for bringing us together to pray.
Thank You that we can come before You ...
---
🙏 Lord, we come to You as we are ...
---
🙏 Father, at the start of this day ...
```
* Separator: a line with only `---` (spaces around are fine). Empty prayers are ignored.
* **To add a prayer:** open the file, add `---` at the end and write it. Nothing else to do (no restart: the file is read at every run).
* **Style rules the model follows are the ones your examples show**: length, address ("You"), emoji at the start, "Amen" at the end of closings. Put the prayers you like most; ten is plenty (the whole list goes into the prompt every time).
* Different language? Write the prayers in that language and add one sentence to the prompts ("Write in Spanish"). The reading stays in the language of the feed.
* Other file names/places: `gospel.opening_prayers_file` / `gospel.closing_prayers_file` (relative to `conf/`, or absolute).

### Prompts (`conf/prompts.json`)

Each prompt is a string or a list of lines (joined with newlines). Placeholders that are replaced before sending:

| Placeholder | Value |
|---|---|
| `{title}` | title of the reading (feed) |
| `{date}` | date of the reading (feed) |
| `{reading}` | the full text of the reading |
| `{prayers}` | all prayers of the list file for that step, joined by `---` (opening and closing only) |

The reflection prompt is your rule set from the skill, nearly verbatim: exactly three questions, one sentence each, addressed to
"you", anchored in a phrase/image/action of the text, no interpretation the text does not support, one about noticing, one about
response, one about the reader's life. `compose()` keeps only the **first three lines** of the answer (`normalise_questions`), so a model that
adds a fourth line or numbering is still handled.

## 4. Configuration (section `gospel`)

| Key | Default | Meaning |
|---|---|---|
| `feed_url` | Evangelizo `evangelizo_rss-am.xml` | RSS/Atom feed; the FIRST entry is used |
| `timeout_seconds` | 20 | wait for the feed |
| `opening_prayers_file` | `opening_prayers.md` | list of opening prayers |
| `closing_prayers_file` | `closing_prayers.md` | list of closing prayers |
| `sources` | JustToThePoint, Be Still Prayer, Pray As You Go, Vatican News Word of the Day | last line: `[{"title": ..., "url": ...}]` |
| `image_count`, `image_folder`, `image_format`, `image_quality` | 2, `~/Pictures/daily-gospel`, `jpg`, 95 | pictures; also the folder of the .md and .json files |

The model itself is `ollama.model` (and `ollama.think`, `ollama.timeout_seconds`, `ollama.keep_alive`...), shared with `explain`,
`deep_study`, etc.

## 5. How to improve things (recipes)

* **Better prayers:** improve the lists first; this has the biggest effect. Then the wording of `gospel_opening` / `gospel_closing`.
* **Different tone/length:** change the sentence counts in the prompts ("Three to five sentences").
* **Better questions:** edit `gospel_reflection`. Test just that step with the model directly: `ml daily-gospel --json | jq .reflection`.
* **Change the feed (another reading, another language):** `gospel.feed_url`. The parser (`mygospel.parse`) takes the first `<item>`/`<entry>`, the body from `content:encoded`/`content` or else `description`/`summary`, HTML → text.
* **Another model for prayers:** today all text calls use `ollama.model`. To use a different one only here, add a key and pass `model=` to `myassistant.payload` in `myprayer.ask_model` (one line).
* **A new section** (for example "intercessions"): (1) add a prompt `gospel_intercessions` and, if you want examples, a file; (2) add a tuple to `steps` in `myprayer.compose` (`("intercessions", "gospel_intercessions", config.…_file)`); (3) put it in `result` defaults and in `render()`; (4) add it to the tests (`tests/test_step14.py`, class `Prayer`). About 15 lines.
* **Email/WhatsApp it:** `ml daily-gospel --json` is the stable interface; pipe it to any script.

## 6. Where the code is

`ml prayer` (Step 20.46): `cmd_prayer` and its helpers `_prayer_ensure`, `_prayer_document`, `_prayer_create_report`, `_prayer_image`, `_prayer_website`, `_prayer_facebook` in `cli/mylauncher.py`; the pure functions (picture names, plain text, site addresses, prompt splitting, the picture report) in `cli/myrevise.py`; the launcher rows in `prayer_items`. They call `cmd_daily_gospel`, `mypost` and `myfacebook` instead of copying them. Tests: `tests/test_prayer.py`.

| File | Functions |
|---|---|
| `cli/myprayer.py` | `split_prayers`, `load_prayers`, `strip_answer`, `fill`, `ask_model`, `prompt_for`, `normalise_questions`, `compose`, `render`, `PrayerError` |
| `cli/mygospel.py` | `fetch`, `parse`, `html_to_text`, `get_gospel`, `show` (feed); the image functions are in images.md |
| `cli/mylauncher.py` | `cmd_daily_gospel`, parser entry `daily-gospel` |
| `cli/myactions.py` | action `daily_gospel` (opens a terminal running `ml daily-gospel`) |
| `cli/myassistant.py` | `load_prompts`, `payload`, `generate`, `stream` (Ollama HTTP) |
| `tests/test_step14.py` | classes `Gospel`, `Prayer` (fake model, no network) |

All network and model access is passed in as parameters (`fetcher`, `opener`, `spawn`, `sleep`), so tests need neither Ollama nor internet.

## 7. Limits and honesty

* The model can write a weak or too long prayer; there is no automatic quality check. Edit the lists/prompts or run again.
* A reading is not checked against a Bible text: it is whatever the feed publishes. The feed is the source of truth.
* The first call loads the model (30–60 s for a 27B model); the three calls then take about a minute together.
* Not yet verified on your Mac with the real model: the answer format of `qwen3.8:27b` for the three prompts (thinking on/off changes the output; `strip_answer` removes `<think>` blocks).
