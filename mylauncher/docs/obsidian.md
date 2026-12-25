# obsidian.md — open your notes in Obsidian with one word (Step 20.65)

`obsidian todo` goes to Obsidian's workspace (Alt + O) and opens your to-do document. `obsidian addLink` and `obsidian addText` add a line to your Temporal notes without opening anything. Everything the commands produce (reports, the shared document, the pictures) now lives in ONE folder, `docs/Temporal`, which Obsidian shows.

## 1. What you type

| In the launcher | In a terminal | What happens |
|---|---|---|
| `obsidian` | `ml obsidian` | lists the documents (✗ = the file does not exist yet) |
| `obsidian todo` | `ml obsidian todo` | goes to workspace O, opens `docs/Agenda/Todo.md` |
| `obsidian addLink https://x.org My title` | `ml obsidian addLink https://x.org My title` | adds `- [My title](https://x.org) — 2026-12-24` to `Temporal/Links temporal.md` |
| `obsidian addText call the dentist` | `ml obsidian addText call the dentist` | adds `- 2026-12-24 14:30 — call the dentist` to `Temporal/temporalDocument.md` |

Details of every option: `ml obsidian -h`. Options: `--list`, `--dry-run` (show, do nothing), `--no-switch` (do not change workspace), `--open` (addLink/addText: also open the file afterwards).

## 2. The file `conf/obsidian.json`

You asked for `obsidian.conf` with name and path; I used **JSON** (your answer), so the file is `conf/obsidian.json`. A default copy is in `defaults/obsidian.json`, and `python3 merge_conf.py` copies it when you have none (it never overwrites yours).

```json
{
  "workspace": "O",
  "app": "Obsidian",
  "add_link_to": "links",
  "add_text_to": "temporal",
  "documents": [
    {"name": "todo",     "path": "{paths.macos}/docs/Agenda/Todo.md"},
    {"name": "temporal", "path": "{paths.macos}/docs/Temporal/temporalDocument.md"}
  ]
}
```

* `name`: one word (letters, digits, `-`, `_`); capitals and dashes do not matter when you type it. `addLink` and `addText` are reserved.
* `path`: a full path; `{paths.macos}` is your `~/macOS` (setting `paths.macos`), so the file survives a move to another Mac.
* `workspace`: the AeroSpace workspace of Obsidian; `""` = never switch. Switching is best effort: no AeroSpace, no problem.
* `add_link_to`, `add_text_to`: the NAMES of the documents that `addLink` / `addText` append to.

Shipped names: `todo`, `agenda`, `daily` (Agenda/Daily Tasks.md), `recipes` (Agenda/Basic recipes.md), `temporal`, `links`, `document`, `website`, `squirrel`. Add your own with one more `{name, path}` line.

## 3. The Temporal folder (what moved)

| What | Before | Now (setting) |
|---|---|---|
| the shared text of `myollama`, `prayer create`, `create image` (no prompt) | `~/document.txt` | `docs/Temporal/document.md` (`myollama.document`, `myollama.response`) |
| the check-website report | `~/check-website.md` | `docs/Temporal/check-website.md` (`check_website.report`) |
| the squirrel report | `~/check-website-squirrel.md` | `docs/Temporal/check-website-squirrel.md` (next to the report) |
| pictures of `create image` | `~/Pictures/mylauncher` | `docs/Temporal/images` (`create_image.folder`) |

**Why `document.md` and not `document.txt`:** Obsidian opens Markdown (and images, PDF) but not `.txt` files. If you prefer `.txt`, set both myollama settings back; `obsidian document` then cannot open it. Your old `~/document.txt` is NOT moved or deleted: copy its text into the new file once if you want it. If an Espanso snippet of yours mentions `~/document.txt`, change it to the new path.

`python3 merge_conf.py` replaces the four old values (it is listed in its UPDATE set); a value you set by hand to something else IS replaced too.

## 4. Set it up (one step at a time)

**What:** let Obsidian know the folder. **Why:** `obsidian://open?path=...` only opens files inside a vault Obsidian already knows. **Do:** open Obsidian once, "Open folder as vault", choose `/Users/nmaximo7/macOS/docs`. **Check:** you see `Agenda` and `Temporal` in its file list. **If it goes wrong:** Obsidian says "vault not found" = the file is outside every vault. **Undo:** close the vault in Obsidian.

**What:** merge the new settings. **Do:** `cd ~/macOS/mylauncher && python3 merge_conf.py --dry-run`, read the list, then `python3 merge_conf.py`, then `mlauto restart`. **Check:** `ml obsidian` lists the nine names. **Undo:** the old file is kept as `conf/myconfiguration.json.bak`.

**What:** try it. **Do:** `ml obsidian todo --dry-run` (shows the address and the workspace), then `ml obsidian todo`. **Check:** Obsidian shows the document on workspace O.

## 5. If something fails

| You see | Meaning | Fix |
|---|---|---|
| `no document called "x"` | name not in obsidian.json | `ml obsidian --list` |
| `... does not exist yet` | the file is missing | create it in Obsidian, or fix the path |
| `open failed (exit 1)` | Obsidian not installed / not found | install it; `open -a Obsidian` must work |
| Obsidian says "vault not found" | file outside every vault | open its folder as a vault |
| `addLink needs a URL` | the first word is not `https://...` | include the scheme |
| `obsidian.json: ...` | a typo in the JSON | the message names the key; fix it |

## 6. Honest limits

Written and tested with fake programs only (no Obsidian, no AeroSpace, no `open` ran). The `obsidian://open?path=` address and the workspace switch have not been tried on your Mac. `addLink` never adds the same URL twice (it looks for the exact text); `addText` always appends. Nothing is ever deleted or rewritten: lines are only added at the end.
