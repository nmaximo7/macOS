"""
mymanual_images.py - manuals of the picture commands: create-image, find-image, copy-image-topic. See myclihelp.py.
"""

from myclihelp import register

register(
    "create-image",
    summary="make a picture from a prompt (mflux, Ollama or OpenRouter)",
    what="""
    Makes ONE picture from a text prompt with an image model and saves it. Three backends can draw it:

    * mflux (the default): free, local, runs on your Mac (FLUX models) from the toolkit's virtualenv; slow (minutes) but private.
    * ollama: an Ollama image model (create_image.ollama_model).
    * openrouter: a paid hosted model (create_image.openrouter_model); the key is in the Keychain.

    With NO prompt at all the prompt is the text of Temporal/document.md (the document you edit with `prayer create` or `myollama`): markdown
    signs are removed and only the first 1500 characters are used. A chat model such as qwen cannot draw: it must be an image model.
    """,
    args={
        "words": """The prompt, as plain words, no quotes needed. A LAST word that starts with / or ~ is taken as the folder to save into
        (`create-image a red fox in the snow ~/Pictures/fox`). No words = the text of Temporal/document.md (setting myollama.document).""",
        "--folder": "Where to save the picture (created if needed). Default: create_image.folder (Temporal/images). Wins over a folder written as the last word.",
        "--backend": "Which drawer to use for this run: mflux, ollama or openrouter. Default: create_image.backend (mflux).",
        "--model": "A different model for the chosen backend (default: the one in the create_image section for that backend).",
        "--no-open": "Do not open the picture afterwards (default: it opens, as create_image.open_after says).",
    },
    gui={"words": "type `create image a red fox in the snow ~/Pictures/fox` (last word = folder). `create image` alone shows two rows: the first uses Temporal/document.md, the second explains how to type a prompt.",
         "--folder": "the last word of what you typed, if it starts with / or ~.", "--backend": "setting create_image.backend.", "--model": "settings create_image.ollama_model / openrouter_model.", "--no-open": "setting create_image.open_after."},
    gui_note="`create image PROMPT [FOLDER]` makes the picture in a terminal and opens it. `create image` with nothing else draws the text of Temporal/document.md.",
    examples=[
        ("ml create-image", "no prompt: draws the text of Temporal/document.md."),
        ("ml create-image a red fox in the snow ~/Pictures/fox", "prompt from the words; saved in ~/Pictures/fox."),
        ("ml create-image a lamp on a table --folder ~/Pictures/test --backend mflux --no-open", "explicit folder and backend, do not open."),
        ("ml create-image a quiet harbour at dawn --backend openrouter --model bytedance-seed/seedream-4.5", "the hosted model of your choice."),
    ],
    exits="0 the picture was made (its path is printed); 1 the drawer failed; 2 the prompt is unusable (for example Temporal/document.md is empty or missing).",
    touches="Writes a picture file in the folder (how it is named: docs/images.md); with --json prints the prompt, the backend and the files as JSON. mflux/ollama run on this Mac; openrouter sends the prompt over the internet. Opens the picture with `open` unless --no-open.",
    needs="mflux: the toolkit's .venv with mflux installed (paths.mflux) and the model downloaded the first time (several GB). ollama: an image model pulled. openrouter: internet and OPENROUTER_API_KEY in the Keychain.",
    see="docs/images.md.",
)

register(
    "find-image",
    summary="the images below a folder that are about a topic",
    what="""
    Looks recursively through a folder and prints the paths of the pictures that are ABOUT a topic ("religious", "mountains"...),
    one per line. A vision model describes each picture ONCE (the description is cached), then the descriptions are matched against
    the topic. The first run on a big folder is slow; the next runs are quick because only NEW pictures are described.

    Without the model (--names-only) only the words of the file and folder names are compared with the topic: instant, but only as good as your file names.
    """,
    args={
        "folder": "The folder to search, including every folder below it.",
        "topic": "What the pictures should be about, plain words: `religious`, `old churches`. Everything after the folder is the topic.",
        "--names-only": "No model: match the topic words only against file and folder names. Instant and offline; misses pictures with unhelpful names.",
        "--refresh": "Forget what the model saw before and describe every picture again (use it after changing the vision model or if descriptions were bad).",
        "--limit": "Describe at most N NEW pictures in this run (0 = no limit). The next run continues where this one stopped, and Ctrl-C keeps what was learned.",
    },
    gui={"folder": "none (terminal only).", "topic": "none (terminal only).", "--names-only": "none.", "--refresh": "none.", "--limit": "none."},
    gui_note="Terminal only. The launcher has `copy_image_topic` for the copying version.",
    examples=[("ml find-image ~/Pictures religious --names-only", "instant, by file names."), ("ml find-image ~/Pictures religious --limit 50", "describe 50 new pictures, then list matches."), ("ml find-image ~/Pictures religious --json", "the matches as JSON.")],
    exits="0 at least one picture matched; 1 nothing matched, or an error (folder missing, model not answering).",
    touches="Reads the pictures; sends them to local Ollama (unless --names-only); writes the description cache (ollama.cache_file, ~/Library/Caches/mylauncher/image-captions.json). Never changes your pictures.",
    needs="Ollama with a vision model (ollama.vision_model) unless --names-only.",
    see="docs/images.md, docs/use_cli.md (section 4.5).",
)

register(
    "copy-image-topic",
    summary="copy the images about a topic to a folder",
    what="""
    Does what `find-image` does, then COPIES the pictures it found into a destination folder. It never overwrites: an identical file
    is skipped, and a different file with the same name gets `_2`, `_3`... The originals are never moved or changed.
    Use --dry-run first to see what would be copied.
    """,
    args={
        "folder": "The folder to search (recursively).",
        "topic": "What the pictures should be about, plain words.",
        "destination": "Where to copy the pictures (created if needed).",
        "--names-only": "No model: match only file and folder names (instant, offline).",
        "--refresh": "Describe every picture again, ignoring the cache.",
        "--limit": "Describe at most N new pictures in this run (0 = no limit); the next run continues.",
        "--dry-run": "Say what would be copied and copy nothing. Always the right first try.",
    },
    gui={"folder": "type `copy_image_topic FOLDER | TOPIC | DESTINATION` (three parts separated by |), or `copy_image_topic TOPIC` to use the `images` section of the settings.", "topic": "the middle part.", "destination": "the last part.",
         "--names-only": "none.", "--refresh": "none.", "--limit": "none.", "--dry-run": "none (the window always copies)."},
    gui_note="`copy_image_topic ~/Pictures | religious | ~/Desktop/rel`.",
    examples=[("ml copy-image-topic ~/Pictures religious ~/Desktop/rel --dry-run", "lists what would be copied."), ("ml copy-image-topic ~/Pictures religious ~/Desktop/rel --names-only", "copies by file name.")],
    exits="0 at least one picture matched (and was copied, or would be with --dry-run); 1 nothing matched or an error.",
    touches="Reads pictures, writes the description cache, COPIES files into the destination folder.",
    needs="Ollama with a vision model unless --names-only.",
    see="docs/images.md.",
)
