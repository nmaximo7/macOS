# fix-description.md — the description of every page that has none or a repeated one (Step 20.77)

The **description** is the line `description: "..."` in a page's front matter. Hugo puts it in the page's `<meta name="description">` tag, and Google shows it
as the grey text under the blue link in search results. A good one is **unique**, says what the reader will find, and has **120 to 160 characters**.
`ml fix-description` writes it with your Ollama model.

## 1. Which pages

| `--only` word | The page is chosen when |
|---|---|
| `missing` (default) | it has no `description`, or an empty one |
| `duplicate` (default) | its description is the same as another page's (capitals and spaces ignored). The first page in path order keeps it; the others get a new one |
| `short` | its description has fewer than 70 characters (usually the title again) |
| `long` | its description has more than 160 characters (search engines cut it) |

A page that already has a good, unique description is never touched.

## 2. What the model writes

One or two sentences of 120–155 characters, in the language of the page (its `language:` field, else guessed from the text), that say what the reader will learn.
It must not start with "This page", "This article" or "Learn about". A page that only lists other pages (`_index.md`) is described from the titles of its section
(the same help `fix-front-matter` gets since Step 20.76). For a duplicate the model is told which description is already used and writes a different one for this page.

A text over 160 characters is cut at the end of a sentence (if that leaves at least 100 characters) or at a word, never ending on "of", "the", "de"... A text under 50
characters is refused. **Two pages never get the same new description**: the second one is reported as failed ("the new description is the same as the one of ...").
Two pages that are exact copies of each other (the `calculus/` and `complex/` twins) therefore cannot both get a new text from the same article: the first is written,
the second is listed in the report, and you decide what to do with the copy (see the website guide: keep one page and use `aliases:` or `canonical`).

## 3. The commands

```
ml fix-description --list              # which pages, no model asked
ml fix-description --limit 3           # write 3 descriptions, show before / after, write nothing
ml fix-description                     # write all of them (nothing is written to your pages)
ml fix-description --apply             # rewrite the pages (uses the saved answers: the model is not asked again)
ml fix-description calculus --apply    # only pages whose path contains "calculus"
ml fix-description --only missing,duplicate,short,long --list   # also the weak ones
```

Also `--model`, `--root`, `--report` (default `~/macOS/docs/Temporal/fix-description.md`), `--backup` (default `~/macOS/docs/Temporal/originals`), `--cache`
(default `~/Library/Caches/mylauncher/descriptions.json`), `--toolkit`. Launcher: type `fix description` (row 1 tries 3, row 2 writes all, row 3 does it).

## 4. Doing it safely (one step at a time)

1. `ml fix-description --list` — see how many pages and why.
2. `ml fix-description --limit 3` — read the 3 before / after. Check the language, the length and that it says something true about the page.
3. `caffeinate -i ml fix-description` — all of them, nothing written to the pages. Ctrl+C is safe: the next run continues from the cache. Read the report in Obsidian.
4. `ml fix-description --apply` — each page is copied to the backup folder first, then only its `description` line is rewritten.
5. `ml fix-description --list` — it should now list only the pages that failed.
6. Undo: copy the page back from `~/macOS/docs/Temporal/originals/<same path>`.

## 5. Honest limits

- The model writes what it understands from the start, the headings and the end of the article. It can be wrong or vague: read a sample.
- It never invents a missing page: when it fails three times in a row the run stops (is Ollama running?).
- Only YAML front matter (`---`) is handled. Like `fix-alt`, a page with Windows line endings (CRLF) is rewritten with Mac line endings.
- Not tested on your real site by me (fake pages and a fake Ollama only).
