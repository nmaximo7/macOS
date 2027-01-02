# fix-front-matter.md — keywords, language and weight of every page (Step 20.75)

The **front matter** is the block between the two `---` lines at the top of a page. `ml check-website` asks for keywords, language (`en` or `es`) and weight.
`ml fix-front-matter` fills them, using your Ollama model.

## 1. What it does

| Field | Rule |
|---|---|
| `keywords` | for EVERY page the model reads the page and writes 12–20 keywords in the language of the page (the old ones are replaced) |
| `language` | for EVERY page the model answers `en` or `es` (the language of the text; code and formulas do not count). If its answer is unusable, a word count decides |
| `weight` | only when missing or empty: a random whole number from 1 to 1000. It is derived from the page path, so the preview and the real run give the same number and a rerun never changes it |

Everything else (title, author, date, categories, featured_image, description, comments, unknown fields) stays exactly as it is. A missing `keywords` or `language` line is inserted in the usual order (keywords, language, title, author...). Keywords are written as your pages do: `keywords: a, b, c` on one line (quoted only when YAML needs it). `description` is written by `ml fix-description`. `featured_image` is filled only on request (section 2b).

## 2. The commands

| What | Command | Launcher |
|---|---|---|
| list what is missing (no model) | `ml fix-front-matter --list` | — |
| 3 pages, before / after (writes nothing) | `ml fix-front-matter --limit 3` | `fix front`, row 1 |
| every page (writes nothing, takes hours) | `caffeinate -i ml fix-front-matter` | row 2 |
| do it | `ml fix-front-matter --apply` | row 3 |
| only the weights (no model) | `ml fix-front-matter --only weight --apply` | — |
| some pages only | `ml fix-front-matter software/windows --apply` | — |

Full manual: `ml fix-front-matter -h`.

## 2b. The default `featured_image` (Step 20.78)

`ml fix-front-matter --only featured_image` gives every page that has **no** `featured_image` (or an empty one) the same default picture, `/maths/images/multiverseai.jpg`
(change it with `--default-image /folder/picture.jpg`). No model is asked, so it is instant. The picture must exist under `static/` (or `assets/`), otherwise the command stops
with exit code 2 before touching anything. A page that already has a `featured_image` is never changed. Preview first, then `--apply`; originals are backed up as always.
It is not part of the default fields, so a normal `ml fix-front-matter` never touches `featured_image`.

## 3. Doing it safely (one step at a time)

1. `ml fix-front-matter --list` — **Check:** the first line gives the number of pages; below, the pages that miss something.
2. `ml fix-front-matter --limit 3` — 3 pages are asked. **Check:** each shows `before` and `->` after; read the keywords and the language. The first call can take a minute (the model loads).
3. `caffeinate -i ml fix-front-matter` — all pages (about 1400; a few seconds each, so possibly 1–3 hours). **Ctrl+C is safe**: answers are saved every 10 pages and when you stop; run the same command to continue. The list is written to `docs/Temporal/fix-front-matter.md` (read it in Obsidian).
4. `ml fix-front-matter --apply` — each page is first copied to the backup folder (`shrink_images.backup`, same relative path), then rewritten. The model is not asked again.

**If it goes wrong:** `cannot talk to Ollama` = start the Ollama app; `the answer has no JSON object` / `three failures in a row` = the model does not follow the format: try another with `--model NAME`; `the page changed since it was scanned` = Hugo or you were editing it, run again.
**Undo:** copy the page back from the backup folder (`~/macOS/docs/Temporal/originals/content/…`).

## 3b. Menu pages (`_index.md`)

A page with almost no text (less than 300 characters, typically an `_index.md`) cannot be described by its own text. The model is then also shown the titles of the pages in the same folder (and of the sub-folders' index pages, at most 40). Step 20.76.

## 4. Honest limits

Tested with fake pages and a fake Ollama, never with your real pages or model. The keywords depend on the model: read the first 3 before the big run, and if you do not like them, change `--model` or `--max-keywords`. Only YAML front matter (`---`) is handled: `+++` (TOML) pages are listed as skipped. A page saved with Windows line endings is written back with Unix ones.
