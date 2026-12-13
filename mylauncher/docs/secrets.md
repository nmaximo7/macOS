# secrets.md — passwords and keys in the macOS Keychain

Written for a novice. Version of this text: mylauncher 0.19.48 (Step 20.45). Code: `cli/mysecret.py` (read its first lines: they explain the same).

## 1. The one rule
**Every pair (name, value) lives in the macOS Keychain, and only there.** Example: name `google`, value `password_of_google`. The Keychain is the encrypted store of macOS (the app "Keychain Access" shows it). The launcher uses the program `security` that comes with every Mac.
Technically each pair is a "generic password" item: **service** = `justtothepoint-toolkit` (setting `secret.keychain_service`), **account** = the name. This is the same entry that `openrouter.py --set-key` writes, so the key you already saved shows up under `OPENROUTER_API_KEY`.

A text file, `~/.config/mylauncher/secrets.env`, exists only as a convenient *view* with your names, comments and `private_notes`.

## 2. The three things you can do

| | Launcher (window) | Terminal | What it does |
|---|---|---|---|
| **A. Show** | `secret google` | `ml secret google` | shows the value **as it is** (no hiding) |
| **B. Set** | `secret-set google password_of_google` | `ml secret-set google password_of_google` | writes the Keychain (creates or replaces) |
| **C. Edit the file** | `keep_secret` | (edit the file by hand) | opens the file as `google=password_of_google` |

### A. Show a secret
* Launcher: type `secret` to list every name with its value; `secret goo` filters (names and comments are searched, never values). **One Enter** copies the value, the window closes and the notification shows it; the clipboard is emptied after 30 s (`secret.clear_seconds`), only if you did not copy something else meanwhile. The row **all** shows everything; **private_vault** shows the private_notes of every entry.
* Terminal: `ml secret google` prints only the value, so you can use it in scripts: `PW=$(ml secret google)`. `ml secret` alone prints every pair. If the name is not in the file but is in the Keychain, it is found too.

### B. Set a secret
* Launcher: `secret-set google password_of_google` then Enter. A value with spaces is fine: `secret-set wifi my home password` (the first word is the name, the rest is the value). `secret set ...` (with a space) works too.
* Terminal: `ml secret-set google password_of_google`; or `ml secret-set google` and you are asked for the value (how it is echoed: `secret.input_echo` = `visible`, `asterisks`, `hidden`). If the value has special characters use quotes: `ml secret-set google 'p@ss w0rd!'`.
* Two small details: the value typed on a command line stays in your shell history and is visible in `ps` for a moment (fine on a private Mac); and the name is added to the file (`google=`) so that `secret` lists it.

### C. Edit the file (`keep_secret`, launcher only)
1. The launcher first moves any pending change into the Keychain (so nothing you typed earlier is lost), then **writes the values of the Keychain into the file** and opens it in your editor:
   ```
   # Google account
   google=password_of_google
   facebook=password_of_facebook
   ```
2. Change a value, or add a line `newname=newvalue`, and save.
3. The **next time any secret is read** (`secret`, `ml secret`, `keep_secret`, `secret-set`…) the changed values are saved in the Keychain and **erased from the file** again (the line becomes `google=`). So passwords sit in the file only while you are editing.
4. Everything else in the file (comments, `NAME.private_notes="""…"""` blocks, the order) is left exactly as it is. A line you did not change is not even rewritten.

Quotes: a value with spaces at the ends, a `#` after a space, or starting with a quote is written between double quotes (`"a #b"`). A value with a line break cannot live on one line: use `ml secret-set` (or put long texts in private_notes).

## 3. Safety nets
* If the Keychain cannot be written (not a Mac, or macOS refused), the value **stays in the file** and is shown from there; nothing is lost. The first time macOS may ask whether `security` may use the items: choose **Always Allow**.
* The file is always rewritten with permissions 600 (only you can read it). `ml doctor` warns if it is readable by others or inside a git repository.
* Removing a line from the file only hides the name from the list; the Keychain item stays. To delete it for good: `security delete-generic-password -s justtothepoint-toolkit -a google`.
* Old files keep working: a line `NAME=keychain` or `NAME=` means "value in the Keychain"; a line `NAME=somevalue` (the old style) is moved into the Keychain the first time and then emptied. Your first `ml secret` after updating does this migration.
* Values never go to the logs or the usage history. The answer the window receives after Enter hides the value.

## 4. private_notes (unchanged)
Many-line notes per entry:
```
google.private_notes="""
# Datos Personales
* Nombre: Máximo Núñez Alarcón
"""
```
Write them with `keep_secret`, `ml secret-notes google "line one\nline two"` or `ml secret-set google VALUE --notes "..."`. They are plain text in the file (they are not in the Keychain) and are shown by `secret private_vault`.

## 5. Settings (`secret` section of `conf/myconfiguration.json`)
| Key | Default | Meaning |
|---|---|---|
| `word` / `edit_word` | `secret` / `keep_secret` | the launcher words |
| `file` | `~/.config/mylauncher/secrets.env` | names, comments, private_notes |
| `keychain_service` | `justtothepoint-toolkit` | the Keychain service |
| `clear_seconds` | 30 | the clipboard is emptied after copying (0 = never) |
| `notify_value` | true | the notification shows the value |
| `input_echo` | visible | how `ml secret-set NAME` shows what you type |
| `reveal_chars` | 4 | no longer used (values are shown as they are); kept so old configurations load |

## 6. Troubleshooting
| You see | Why | Do |
|---|---|---|
| `not in the Keychain yet: run ml secret-set NAME` | the name is in the file but has no value | `ml secret-set NAME VALUE` |
| a password I typed in `keep_secret` is still in the file | nothing has read the secrets yet | run `ml secret` (it is moved into the Keychain) |
| `NOT saved (… not found (is this a Mac?))` | no `security` program | works only on macOS; the value stays in the file |
| macOS asks for permission | first use of an item | Always Allow |

## 7. Examples
```
ml secret-set google password_of_google          # save
ml secret google                                  # password_of_google
ml secret                                         # every pair
PW=$(ml secret google) && echo "$PW" | pbcopy     # use it in a script
```
In the launcher: `secret-set facebook my fb password` ↵, then `secret fa` ↵ (copies it).

## 8. Opening KeePassXC and the Passwords app with a secret (`unlock`, Step 20.20 / 20.21)
**Goal:** open a password app without typing its master password, using a secret that is already in the Keychain.

### The pairs (`conf/myconfiguration.json`, section `unlock`)
```json
"unlock": {
  "keepassxc_program": "/Applications/KeePassXC.app/Contents/MacOS/keepassxc",
  "apps": [
    {"app": "keepassxc", "key": "keypasswd", "database": "/Users/nmaximo7/macOS/KeePassXC/Documents/Passwords/passwords.kdbx"},
    {"app": "Passwords", "key": "basic", "mode": "clipboard", "clear_after": 30}
  ]
}
```
`app` is what you type after `ml unlock` (any case; `keepassxc` is KeePassXC, anything else is the **name of a Mac app**). `key` is the **name** of the secret in the Keychain (see section 2): the value is never written in a setting. `database` is KeePassXC's `.kdbx` file (no key file is supported). To add an app, add one more pair. The launcher favorites `keepassxc` and `passwords` just run `ml unlock keepassxc` and `ml unlock Passwords`.

### KeePassXC: automatic
KeePassXC has a command line option, `--pw-stdin` (*"Reads password of the database from stdin"*). `ml unlock keepassxc` starts the program itself and writes the password into a **pipe** (a private tube between two programs), so the password never appears in `ps`, in a log or in your shell history. The first time, macOS may ask whether `security` may read the Keychain item: choose *Always Allow*.

### Passwords (the macOS app): you paste, it is copied for you
**What I tried first, and why it was dropped:** the Passwords app has no command line option, so version 20.20 *typed* the password into its lock screen with AppleScript (`System Events` `keystroke`). On your Mac it **did not work**, even with *Ghostty* enabled in *Privacy & Security > Accessibility* and *Input Monitoring*. macOS protects the lock screen of Passwords (it is a system authentication window): programs are not allowed to type into it. That mode still exists (`"mode": "type"`) but is **not the default**.

**What it does now (`"mode": "clipboard"`, the default):**
1. `open -a Passwords` opens the app;
2. the secret `basic` is **copied to the clipboard** (`pbcopy`, the password goes through its standard input, never on a command line);
3. a **notification** says *"Passwords is open and its password is in the clipboard: press Command+V, then Enter"* (the favorite runs in the background, so the notification is how you learn it worked);
4. **you** click the password box, press **Command+V** and **Enter**;
5. after `clear_after` seconds (30) the clipboard is **emptied again, but only if it still holds that password** (a background shell compares a SHA-256 *fingerprint*: if you copied something else meanwhile, it is left alone). `"clear_after": 0` never empties it.

**Safety, honestly:** for those 30 seconds the password is in the clipboard, so any program (and any clipboard manager: Raycast, Paste, Alfred...) can read it, and *Universal Clipboard* may send it to your iPhone. If you use a clipboard manager, make it ignore the clip or use `"clear_after": 10`. Hold the same rule as for `ml secret`: this is a convenience for a personal computer.

**Settings of a pair:** `mode` (`"clipboard"` or `"type"`), `clear_after` (0-600 seconds), `wait` (type mode only: seconds to wait for the lock screen). A wrong value stops `ml` at start with a message that names the setting (for example `unlock.apps[1].mode`).

### The command
`ml unlock keepassxc` · `ml unlock Passwords` · `ml unlock` alone lists the names and exits (it never opens "the first one"). Add `--json` for a one-line answer. Errors: the secret does not exist (`ml secret-set basic`), the app cannot be opened, `pbcopy` is missing (not a Mac).

### Troubleshooting
* *"the secret 'basic' cannot be read"* — create it: `ml secret-set basic THE-PASSWORD`, and check the name with `ml secret`.
* *Nothing in the clipboard after 30 s* — correct, it was emptied. Run the favorite again.
* *The notification does not appear* — System Settings > Notifications: allow *Script Editor* / *osascript*; the clipboard still works.
* **Not tested on a real Mac:** the KeePassXC pipe, the clipboard flow with your Keychain. The logic is covered by tests with fakes (what is copied, what is never on a command line, the fingerprint, the failures).

## 9. The `bankinter` favorite (Step 20.22)
`favorites bankinter` does exactly three things and nothing else:
1. opens `https://bancaonline.bankinter.com/gestion/login.xhtml` **in Zen** (`open -a "Zen" URL`);
2. goes to Zen's workspace (**Z**, through AeroSpace);
3. copies **`bankinterUsername;bankinterPassword`** (the VALUES of those two Keychain secrets, joined by `;`) to the clipboard, with `ml copy-secrets --sep ';' bankinterUsername bankinterPassword`.
**Plain on purpose** (your decision): nothing is typed into the page, no automation, no script that could press a button. You paste and decide. Bankinter also asks for Google Authenticator, a second lock that this does not touch.
* **Create the two secrets once:** `ml secret-set bankinterUsername` and `ml secret-set bankinterPassword` (the value is asked for, nothing is shown in a history).
* **The separator:** you wrote "separated by commas" and showed `;` in the example. I used `;` (a comma could appear in a password). To change it, edit `--sep ';'` in `conf/favorites.json`.
* **Because it is one clip**, you paste it into the first box and move the second half by hand, or paste twice and delete; if you prefer two separate copies (user first, then password), tell me.
* **Typed as `bankinter`** (Step 20.47, `"direct": true`): you no longer need `favorites bankinter`.
* **"The last characters of my password are cut"?** Two usual causes, and the program cannot tell which, so check in this order: (1) the login page's first box limits how many characters it accepts (a *maxlength*): pasting the whole `user;password` clip there drops the end of the password. Paste the clip somewhere without a limit (a Notes window, or Zen's address bar), cut the password part from there, and paste it into the password box. (2) The secret itself was saved short. Run `ml copy-secrets --lengths --sep ';' bankinterUsername bankinterPassword`: it prints how many characters each secret has (never the secret). If the password length is smaller than the real one, save it again with `ml secret-set bankinterPassword`. Afterwards `pbpaste | wc -m` counts the clipboard text (user + `;` + password).
* **Safety, same as Passwords:** the clipboard is emptied after 30 s only if it still holds that text (`--clear-after 0` never; any clipboard manager can read it meanwhile, and Universal Clipboard may send it to your iPhone). The notification and the terminal message name the **secrets**, never the values.
* If a secret does not exist you get a notification and the message *"the secret ... cannot be read; save it with ml secret-set ..."*; nothing is copied. Zen still opens.
* Command: `ml copy-secrets [--sep S] [--clear-after N] NAME...` (the code is `copy_secrets` and `put_in_clipboard` in `cli/myunlock.py`, shared with the Passwords flow).
