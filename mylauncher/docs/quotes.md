# quotes.md — quotes for your articles, and a new quote in your fortunes file (`ml quotes`)

## 1. What it does
Two commands, both about your fortunes file (`~/macOS/docs/assets/fortunes`, setting `quotes.fortunes`):

| Command | What happens |
|---|---|
| `ml quotes create PAGE.md` | proposes 3 quotes that fit that article. **Writes nothing**: you copy the ones you like |
| `ml quotes create` | no page: 3 general quotes |
| `ml quotes add "QUOTE"` | appends the quote to the fortunes file |

In the launcher: `quotes create /path/page.md`, `quotes add The computer was born to solve problems that did not exist before.` and Enter (a terminal opens, so you see the result).

## 2. `quotes add`
```
ml quotes add "The computer was born to solve problems that did not exist before."
ml quotes add "Be kind. -- Plato"             # the author at the end, after ' -- '
ml quotes add "Be kind." --author Plato
```
It adds this to the end of the file (the format you asked for):
```
%
The computer was born to solve problems that did not exist before.
    -- Anonymous
```
* **Only appends.** Nothing that is in the file changes. If the file's last line is already a `%`, no second one is written.
* **No duplicates.** A quote that is already in the file (same letters, ignoring punctuation and line breaks) is refused with a message.
* The author is `Anonymous` unless you give one.
* A line made only of `%` inside the quote is refused (it would cut the quote in two).
* If `quotes.fortunes` is a **folder**, the quote goes to a file named `mine` in it.
* If the file does not exist yet, it is created.
* **Index files.** The Unix `fortune` command needs an index (`strfile fortunes`) after the file changes. Your script reads the text file directly, so it needs nothing; only run `strfile` if you also use the `fortune` command.
* In a terminal, quote the text: an unquoted `;`, `'` or `--` is read by the shell.

## 3. `quotes create`
Your rules of `content_quotes.py`, kept: only quotes **with an author**; 25–420 characters and at most 6 lines; on-topic first (file name or key words); then the ones sharing words with **this page** (title, keywords, categories, headings, text); **never** a quote already in your articles (`quotes.site_folder`); at most one quote per author; a little randomness, so running it twice gives other quotes.
The topic is `quotes.topic` (`auto` = taken from the page's categories/keywords; or `technology`, `maths`, `humor`, `science`, `wisdom`, `education`; `--topic ""` = any); `--count 5` asks for more.

What is **not** ported: the online sources (zenquotes, dummyjson), `quotes-library`, the system `fortune` command and the Rich colours. Only your file is used, so it works offline and needs nothing installed. If you want another source back, say so.

## 4. If something goes wrong
| Message | Meaning |
|---|---|
| `the fortunes file was not found` | the path in `quotes.fortunes`; `ml quotes add "..."` creates it |
| `no usable quote in ...` | the file has no quote with an author and a good length |
| `this quote is already in ...` | nothing was added |
| `cannot read the page` | the path of the `.md` is wrong |
| `the site folder ... was not found` (a note) | `quotes.site_folder` (default `/Volumes/MacDatosMaster/justtothepoint/content`) is not mounted: the quotes are still proposed, but ones already used in articles are not excluded |
| **not tested** | on your real files; the tests use made-up ones |

## 5. Where the code is
`cli/myquotes.py`, `cmd_quotes` and `quotes_items` in `cli/mylauncher.py`, settings `quotes` in `myconfiguration.json`, tests `tests/test_quotes.py`. Tour: `03-implementation.md` 11.5d4c.
