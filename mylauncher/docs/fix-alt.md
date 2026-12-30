# fix-alt.md — real alt texts for the pictures of my pages (Step 20.69)

An **alt text** is the short description of a picture. Blind visitors hear it, search engines read it, and it shows when the picture does not load.
squirrelscan complained about pictures with no alt text (`![](pic.jpg)`) and about alt texts that are only the file name (`![pic.jpg](pic.jpg)`).
`ml fix-alt` finds them and asks your Ollama **vision** model for one sentence per picture.

## 1. The commands

| What | Command | Launcher |
|---|---|---|
| only list the pictures that need an alt text (no model) | `ml fix-alt --list` | — |
| describe 3 pictures, show before / after (writes nothing) | `ml fix-alt --only short --limit 3` | `fix alt`, row 1 |
| describe all, show before / after (writes nothing) | `ml fix-alt` | `fix alt`, row 2 |
| do it | `ml fix-alt --apply` | `fix alt`, row 3 |
| only some pages | `ml fix-alt selfhelp/oral-hygiene --apply` | — |

Full manual: `ml fix-alt -h`.

## 2. What counts as "needs an alt text"

* missing or empty alt;
* the alt is EXACTLY the file name (`los5b2c4` for `Los5B2C4.jpg`, with or without extension, any capitals), ends with `.jpg`... or is a word with underscores (`The_Hymn_1`). A name in normal words ("Cauchy Integral Formula") is accepted;
* a generic word (`image`, `photo 2`, `captura`...).

Where it looks: Markdown pictures `![alt](src)`, HTML `<img src=… alt=…>` and the Hugo shortcode `figure`, in `content/**/*.md`. **Skipped:** code blocks,
`inline code`, the front matter, pictures on other sites, files that cannot be found.

`--only short` replaces EVERY alt text of 3 words or fewer (`--short-words N` changes the 3); longer alt texts stay. `--only missing,name,generic` chooses the problems: `missing` (no alt), `name` (alt = file name), `generic` (alt = "Image", "Photo 2"). The launcher rows use `short`. Pictures on other sites are not listed (nothing can be done). The model is asked for at most 15 words; endings like "with a" are removed.

## 3. Doing it safely (one step at a time)

1. `ml fix-alt --list` — **Check:** the first line says how many pictures in how many pages. Nothing else happens.
2. `ml fix-alt --limit 3` — the model describes 3 pictures. **Check:** each shows `before:` and `after:`; read the three sentences. The first time can take a minute (the model loads).
3. If the sentences are good: `ml fix-alt` (all pictures; the 3 already done come from the cache), read the list (also written to `docs/Temporal/fix-alt.md`).
4. `ml fix-alt --apply` — each page is first copied to the backup folder (`shrink_images.backup`, same relative path), then rewritten. The descriptions come from the cache: the model is not asked again.

**If it goes wrong:** `cannot talk to Ollama` = start the Ollama app; `does not support images` / `the model returned no text` = the model is not a vision model: set `ollama.vision_model` (for example `ollama pull qwen2.5vl` or `gemma3`) and use `--model NAME`; `three failures in a row` = same; `the page changed since it was scanned` = Hugo or you were editing it, run again.
**Undo:** copy the page back from the backup folder (`~/macOS/docs/Temporal/originals/content/…`).

## 4. How the sentences are made

Spanish: `lang:`, `page.es.md`, or a folder `selfhelpes` next to `selfhelp`. The prompt asks for one sentence of at most 125 characters, no "Image of", in the language of the page (`lang:` in the front matter, a name like `page.es.md`, or `--language`; else English) and tells the model the page title. The answer is cleaned (first line, no quotes or brackets, cut at a word end). The same picture used in several pages is described once.

A long run can be stopped with Ctrl+C at any time: the descriptions are saved every 10 pictures and when you stop, and the next run continues from there. To keep the Mac awake during a long run: `caffeinate -i ml fix-alt --only short`.

## 5. Honest limits

Tested with fake pages and a fake Ollama, never with your real pages or model. A description can be wrong or too generic: read the list before `--apply`, and edit the page by hand for those you do not like. Alt texts for pictures written with other shortcodes than `figure` are not covered.
