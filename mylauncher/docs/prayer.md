# prayer.md — how the guided prayer of `daily_gospel` is made

For you (to edit and extend), for me (Claude, in a future session) and for anyone who reads the code later.
Companion file: `images.md` (the pictures). Version of this text: mylauncher 0.16.0.

## 1. What you get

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
| `image_count`, `image_folder`, `image_format`, `image_quality` | 3, `~/Pictures/daily-gospel`, `jpg`, 95 | pictures; also the folder of the .md and .json files |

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
