# emoji.md — find, copy and favorite emoji

Written for a novice. Version of this text: mylauncher 0.19.2 (Step 19, batch 3). Code: `cli/myemoji.py` (data and search), the `emoji_*` functions in `cli/mylauncher.py` (rows and commands), `copy_emoji` / `emoji_favorite` in `cli/myactions.py`.

## 1. What you get

| Launcher (window) | Terminal | What it does |
|---|---|---|
| `emoji` | `ml emoji` | the categories (with how many emoji each has) |
| `emoji my_favorites` | `ml emoji my_favorites` | your favorites |
| `emoji smileys` | `ml emoji smileys` | one category |
| `emoji brain` | `ml emoji brain` | search ALL emoji by name |
| `emoji smileys happy` | `ml emoji smileys happy` | a category AND words |
| Enter on a row | `ml emoji brain --copy` | copies the emoji (the window also pastes it where you were typing) |
| `emoji-add 🧠` | `ml emoji-add 🧠` | adds that emoji to my_favorites |
| `emoji-add brain` | `ml emoji-add brain` | search; the rows show each emoji **with its name** (the caption); Enter on the one you want |
| `emoji-remove brain` | `ml emoji-remove brain` | takes it out of my_favorites |

`emoji add brain` and `emoji remove brain` (with a space) work too.

## 2. The categories

`my_favorites`, `smileys` (Smileys & Emotion), `people` (People & Body), `animals` (Animals & Nature), `food` (Food & Drink), `travel` (Travel & Places), `activities`, `objects`, `symbols`, `flags` (all the countries).
You may shorten them: `emoji fav`, `emoji smiley`, `emoji sym`, `emoji peo`. Other words that work: `faces`, `nature`, `drinks`, `places`, `sport`, `things`, `countries`...
Categories follow the Unicode groups; a few emoji may sit in a neighbouring category (the data was classified by code-point ranges). A search by name (`emoji brain`) always finds them anyway.

## 3. Examples

```
emoji                      -> My favorites 10 emoji · Smileys & Emotion 161 emoji · ... (Enter on a row opens it)
emoji smileys sleep        -> 😴 sleeping face, 💤 zzz...
emoji pray                 -> 🙏 person with folded hands (it has the extra word "pray"), 📿 prayer beads...
emoji flags spain          -> 🇪🇸 flag: spain
emoji-add 🕯️               -> ⭐ ... added to my_favorites
```
In a terminal:
```
ml emoji flags spain --copy      # prints it and copies it to the clipboard
ml emoji smileys --limit 0       # all of them (default shows 50)
ml emoji brain --json            # for scripts
ml emoji-add earth               # several match: it lists them, you type a number
```

## 4. Favorites
They live in `~/.config/mylauncher/emoji-favorites.json` (setting `emoji.favorites_file`):
```json
{"favorites": ["🙏", "❤️", "🧠"]}
```
If the file does not exist you see the defaults (🙏 ❤️ 😀 👍 🔥 ✨ ✅ 🕯️ 📖 🧠); the first `emoji-add` or `emoji-remove` writes the file. You can edit it by hand (a broken file is ignored and the defaults are shown). Favorites are marked ⭐ in every list and come first in a search. Any emoji can be added by pasting it: `emoji-add 🧿`, even one that is not in the built-in list.

## 5. Settings (`emoji` section of `conf/myconfiguration.json`)
| Key | Default | Meaning |
|---|---|---|
| `favorites_file` | `~/.config/mylauncher/emoji-favorites.json` | where your favorites are |
| `paste` | true | after copying, press Command+V where you were typing (like the snippets) |

The word `emoji` cannot be used as a quicklink keyword. Your Espanso group `;e` (emoji snippets) is a different thing: it keeps working with `;e`.

## 6. Where the data comes from, and its limits
`cli/emoji_data.json`: 1,634 entries `[emoji, name, category, extra words]`, built once by `tools/make_emoji_data.py` from Python's official Unicode names (Unicode 15.1) and the country names of Node's ICU. **Not included:** skin-tone variants and families/couples (they are several characters glued together), and emoji newer than Unicode 15.1 that Python does not know yet. For those use the macOS picker (Control+Command+Space), then `emoji-add` the one you pasted.
To improve a search add words to `ALIASES` in `tools/make_emoji_data.py` and run (needs Node):
```
node tools/dump_emoji.mjs > /tmp/dump.json
python3 tools/make_emoji_data.py /tmp/dump.json > cli/emoji_data.json
```

## 7. Troubleshooting
| You see | Why | Do |
|---|---|---|
| "Emoji: the data file is missing" | `cli/emoji_data.json` was not copied | unzip the delivery again (without `-x` on `cli/`) |
| the emoji is copied but not pasted | the app you came from did not take Command+V | set `emoji.paste` to false and paste yourself |
| the emoji looks like a black-and-white symbol | the font draws the text version | the launcher adds the "emoji" selector for you; if it still looks plain it is the font of that app |

## 8. Suggestions (not done)
1. Recently used emoji (a `my_recent` category).
2. Skin tones for 👍 🙏 ... (`emoji 👍 dark`).
3. More extra words in other languages (Spanish: `emoji rezar`).
