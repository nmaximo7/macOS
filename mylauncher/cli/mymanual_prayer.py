"""
mymanual_prayer.py - manuals of the daily prayer commands: prayer, daily-gospel, daily-gospel-image, daily-gospel-post, daily-gospel-facebook.
See myclihelp.py.
"""

from myclihelp import register

PRAYER_FILES = """
Everything of the day lives in gospel.image_folder (default ~/Pictures/daily-gospel), named by date: DATE-gospel-prayer.md/.json/.html (what the generator made),
DATE-prayer-revised.md (YOUR document: the one the posting commands read) and the pictures. Temporal/document.md holds the revised prayer as plain text.
"""

register(
    "prayer",
    summary="the daily prayer: create, then post it (website, facebook)",
    what="""
    The review workflow of the daily prayer, in four actions. The rule that matters most: ONLY `create` ever makes anything.
    `website` and `facebook` NEVER make a prayer, a picture or a document; if something is missing they stop and tell you to run `create`.

    * create: makes today's prayer and pictures (once a day; it reuses what exists), then YOUR editable document, opens it in your editor,
      puts the text in the clipboard, writes Temporal/document.md and prints the image prompt and where everything is.
    * website: builds the Hugo post from YOUR revised document and sends it and the pictures it names to your server (the launcher asks first).
    * facebook: puts YOUR revised text in the clipboard; the browser pastes it and attaches the pictures; you press Post yourself.
    * image: OLDER command, kept for habit: makes ONE new picture from a prompt (NewVersion). The launcher now uses `create image` instead.

    A normal day: `ml prayer create`, edit the document, `ml prayer website`, `ml prayer facebook`.
    """,
    args={
        "action": "create | image | website | facebook (see above). Required: with none, this manual is printed.",
        "prompts": "image only: ONE prompt, with or without quotes (one picture per command). None = the text of Temporal/document.md. Any other action refuses extra words (exit 2).",
        "--refresh": "create only: make everything again from scratch. The old files and pictures are MOVED to an old/ folder inside the prayer folder, never deleted. Takes a long time (pictures).",
        "--no-edit": "create only: do not open the document in your editor (edit.editor, VS Code by default).",
        "--no-open": "create and image: do not open the pictures folder in Finder when finished.",
        "--backend": "create and image: draw the pictures with mflux, ollama or openrouter instead of create_image.backend.",
        "--dry-run": "website: only PRINT the ssh/scp commands that would send the post and pictures, send nothing. facebook: open no browser. The safe first try.",
        "--no-upload": "website only: write the Hugo post file (DATE.md) but send nothing to the server.",
        "--draft": "website only: write `draft: true` in the post's front matter, so the site does not show it yet.",
        "--new-title": "website only: ask the model for another title and description (otherwise the ones kept in DATE-gospel.json are used).",
        "--copy-only": "facebook only: only put the text in the clipboard; open no browser.",
        "--cdp": "facebook only: connect to a Chrome you started yourself with --remote-debugging-port=9222 (useful when the automatic browser is blocked or you are already signed in).",
    },
    gui={"action": "type `prayer` for the steps, or `prayer create`, `prayer website`, `prayer facebook`. `prayer image` was replaced by `create image`.", "prompts": "use `create image your prompt` instead.",
         "--refresh": "none (terminal only).", "--no-edit": "none.", "--no-open": "none.", "--backend": "setting create_image.backend.", "--dry-run": "none (the launcher asks before sending).",
         "--no-upload": "none.", "--draft": "setting post.draft.", "--new-title": "none.", "--copy-only": "none.", "--cdp": "setting facebook.cdp_port."},
    gui_note="Type `prayer`: you see create, website and facebook. Each one runs in a terminal; website asks for confirmation first.",
    examples=[
        ("ml prayer create", "makes (or reuses) today's prayer + pictures, opens the document, copies the text."),
        ("ml prayer create --refresh --no-edit", "start over (old files moved to old/), without opening the editor."),
        ("ml prayer website --dry-run", "writes nothing remote: prints the ssh/scp commands."),
        ("ml prayer website --draft", "post it, hidden (draft: true) until you publish it."),
        ("ml prayer facebook --copy-only", "only the clipboard."),
        ("ml prayer image a lamb on a green hill at dawn", "one NewVersion picture (older command)."),
    ],
    exits="0 done; 1 a problem (the prayer or pictures could not be made, or website/facebook found something missing and tell you to run `ml prayer create`); 2 wrong use (no action, or extra words after an action that takes none).",
    touches=PRAYER_FILES + "\nwebsite: writes DATE.md, then ssh/scp to post.remote_host. facebook: clipboard + Chrome through Playwright. create: runs Ollama and the image model, opens your editor and Finder.",
    needs="Ollama and an image backend for create; ssh access to your server for website; Playwright and Chrome for facebook.",
    see="docs/prayer.md, docs/post.md, docs/facebook.md, docs/images.md.",
)

register(
    "daily-gospel",
    summary="today's Gospel as a guided prayer, with pictures (once a day)",
    what="""
    Makes EVERYTHING for today's Gospel, once a day: it reads the Gospel from the Evangelizo feed (word for word), has the local model write
    an opening prayer, three reflection questions and a closing prayer, makes the pictures, and saves the result as a Markdown, a JSON and an HTML page.
    Run again the same day it shows the saved prayer at once (no feed, no model, no pictures). Pictures take minutes each.

    This is the generator behind `ml prayer create`; use `prayer create` for the full review workflow.
    """,
    args={
        "--plain": "Only the reading from the feed: no model, no prayers, no files. The first version of the command.",
        "--no-images": "The prayer only, no pictures. A later normal run makes just the missing pictures.",
        "--count": "How many pictures to make (default gospel.image_count, 2).",
        "--folder": "Where to save the files and pictures (default gospel.image_folder, ~/Pictures/daily-gospel).",
        "--backend": "Draw the pictures with mflux, ollama or openrouter instead of create_image.backend.",
        "--refresh": "Make today's prayer and pictures again even if the files exist. Careful: the older daily-gospel --refresh DELETES the old pictures (prayer create --refresh moves them instead).",
        "--open": "Also open the finished page DATE-gospel-prayer.html in the browser.",
        "--no-open": "Do not open the page when it is finished.",
    },
    gui={"--plain": "none.", "--no-images": "none.", "--count": "setting gospel.image_count.", "--folder": "setting gospel.image_folder.", "--backend": "setting create_image.backend.",
         "--refresh": "none.", "--open": "the window opens the page itself when the prayer exists.", "--no-open": "none."},
    gui_note="Type `daily_gospel` and press Enter: if today's prayer and pictures exist, the finished page opens in the browser; otherwise a terminal makes them first (about 30 minutes) and then opens it.",
    examples=[("ml daily-gospel", "everything, once a day."), ("ml daily-gospel --plain", "only today's reading."), ("ml daily-gospel --no-images --open", "prayer only, then open the page."), ("ml daily-gospel --count 1 --folder ~/Pictures/test", "one picture, saved elsewhere (a test).")],
    exits="0 done; 1 a problem (the feed or the model failed).",
    touches=PRAYER_FILES + "\nFetches the feed (gospel.feed_url) and runs Ollama and the image model.",
    needs="Internet for the feed, Ollama for the prayers, an image backend for the pictures.",
    see="docs/prayer.md, docs/images.md.",
)

register(
    "daily-gospel-image",
    summary="image prompt from today's Gospel, then its pictures",
    what="""
    From today's Gospel the model writes a short THEME NAME and an IMAGE PROMPT, then the pictures are drawn and named after the theme
    (for example Jesus_Good_Shepherd_1.jpg). Use --prompt-only to see the prompt without spending minutes on pictures.
    """,
    args={"--count": "How many pictures (default gospel.image_count).", "--folder": "Where to save them (default gospel.image_folder).",
          "--backend": "mflux, ollama or openrouter instead of create_image.backend.", "--prompt-only": "Only write and print the theme and the prompt; draw nothing.", "--no-open": "Do not open the folder afterwards."},
    gui={"--count": "setting gospel.image_count.", "--folder": "setting gospel.image_folder.", "--backend": "setting create_image.backend.", "--prompt-only": "none.", "--no-open": "none."},
    gui_note="Type `daily_gospel_image`: pictures from today's Gospel appear in the pictures folder.",
    examples=[("ml daily-gospel-image --prompt-only", "only the theme and prompt."), ("ml daily-gospel-image --count 1", "one picture.")],
    exits="0 done; 1 a problem.",
    touches="Fetches the Gospel, runs Ollama and the image model, writes the pictures into the folder.",
    needs="Internet, Ollama, an image backend.",
    see="docs/images.md, docs/prayer.md.",
)

register(
    "daily-gospel-post",
    summary="today's prayer as a Hugo post on your server",
    what="""
    Writes today's prayer as a Hugo post (content/prayer/DATE.md, with front matter whose title and description the local model writes)
    and copies the post and its pictures to your server with ssh/scp. If today's prayer or pictures are incomplete it makes them first.
    NOTE: since Step 20.60 the review workflow is `ml prayer website`, which posts YOUR revised document; this older command posts the generated prayer as it is.
    """,
    args={"--dry-run": "Write the post file locally and only PRINT the ssh/scp commands; send nothing. The safe first try.",
          "--no-upload": "Only write DATE.md; send nothing.", "--draft": "Write `draft: true` in the front matter, so the site does not show the post yet.",
          "--new-title": "Ask the model for another title and description instead of the kept ones."},
    gui={"--dry-run": "none (the launcher asks you to confirm).", "--no-upload": "none.", "--draft": "setting post.draft.", "--new-title": "none."},
    gui_note="Type `daily_gospel_post`; confirm; a terminal writes DATE.md and copies it to the server. Then open http://192.168.1.46:1313/prayer/DATE/.",
    examples=[("ml daily-gospel-post --dry-run", "prints the ssh/scp commands only."), ("ml daily-gospel-post --draft", "post it, hidden."), ("ml daily-gospel-post --no-upload", "only the local file.")],
    exits="0 written (and sent unless --no-upload / --dry-run); 1 a problem (the prayer could not be completed, the server is unreachable: the post stays saved locally and the same command can be repeated).",
    touches="Writes the post file; runs ssh/scp to post.remote_host: pictures to post.remote_images_dir, post to post.remote_post_dir.",
    needs="ssh access to your server (key in the Keychain/agent).",
    see="docs/post.md.",
)

register(
    "daily-gospel-facebook",
    summary="today's prayer as a Facebook post (you press Post)",
    what="""
    Puts today's prayer text in the clipboard and, with Playwright and Chrome, opens Facebook, pastes it and attaches the pictures. YOU press Post:
    nothing is published without you. The text has no Hugo front matter and no picture lines. It does NOT publish on your website (that is `daily-gospel-post`).
    Since Step 20.60 the review workflow is `ml prayer facebook`, which posts YOUR revised text.
    """,
    args={"--copy-only": "Only put the text in the clipboard; open no browser.", "--dry-run": "Like --copy-only: clipboard plus a printout of what would happen, no browser.",
          "--cdp": "Connect to a Chrome that you started with --remote-debugging-port=9222 instead of opening a new one."},
    gui={"--copy-only": "none.", "--dry-run": "none.", "--cdp": "setting facebook.cdp_port."},
    gui_note="Type `daily_gospel_facebook`; a terminal asks you to sign in to Facebook and press Enter; the text and pictures appear; you press Post.",
    examples=[("ml daily-gospel-facebook --copy-only", "only the clipboard."), ("ml daily-gospel-facebook", "clipboard + browser.")],
    exits="0 done; 1 a problem (prayer incomplete, browser failure).",
    touches="Writes the clipboard; starts Chrome through Playwright (profile facebook.profile_dir).",
    needs="Playwright and Chrome; a Facebook account signed in.",
    see="docs/facebook.md, docs/post.md.",
)
