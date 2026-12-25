"""
mymanual_ai.py - manuals of the AI commands (local Ollama and hosted OpenRouter): explain, deep-study, describe-image, myollama, quotes, daily-briefing.
See myclihelp.py for how the manuals are used.
"""

from myclihelp import register

LOCAL_NEEDS = """
Ollama installed and running (the program starts it for you when ollama.autostart is true) and the model of ollama.model downloaded (`ollama pull MODEL`).
The prompt text lives in conf/prompts.json, so you can change how it explains without touching code.
"""
HOSTED_NEEDS = """
Internet, and an OpenRouter key in the Keychain (service openrouter.keychain_service, account OPENROUTER_API_KEY; save it with `ml secret-set OPENROUTER_API_KEY`).
A busy free model is retried (openrouter.retries). The model is openrouter.model (default openrouter/free).
"""


def explain_like(name, summary, what, prompt_name, hosted):
    """Register one of the explain / deep-study commands (they differ only in the prompt and in where the model runs)."""
    word = name.replace("-", "_")
    register(
        name,
        summary=summary,
        what=what + ("\n\nThis is the HOSTED version: the question goes to OpenRouter over the internet. The local version never leaves your Mac." if hosted
                     else "\n\nThis is the LOCAL version: the model runs on your Mac with Ollama; nothing leaves the computer."),
        args={"topic": "The concept to explain, as plain words, no quotes needed: `quantum entanglement`, `recursion`, `entropy`. Everything you type after the command is the topic."},
        gui={"topic": f"type `{word} quantum entanglement` and press Enter: a terminal opens and the answer is written there as it is produced."},
        gui_note=f"`{word} TOPIC` in the window opens a terminal with the answer streaming in.",
        examples=[(f"ml {name} recursion", "the answer is written in your terminal as the model produces it."), (f"ml {name} quantum entanglement", "several words are one topic.")],
        exits="0 answered; 1 a problem (the model is not installed, did not answer within its timeout, no key for OpenRouter); 2 no topic given.",
        touches=f"Sends the topic with the `{prompt_name}` prompt of conf/prompts.json to " + ("OpenRouter." if hosted else "your local Ollama.") + " Writes nothing on disk.",
        needs=(HOSTED_NEEDS if hosted else LOCAL_NEEDS),
        see="docs/llm.md" + ("" if hosted else ", docs/settings.md (section ollama)."),
    )


explain_like("explain", "explain a concept to a beginner (local model)", "Explains a concept the way a good teacher would to a complete beginner, with simple words and an example.", "explain", False)
explain_like("deep-study", "deep, intuitive understanding of a concept", "Goes deeper than `explain`: intuition, analogies, worked examples and WHY it works, for when you want to really understand, not only know.", "deep_study", False)
explain_like("explain-openrouter", "explain a concept (hosted model, OpenRouter)", "The same beginner explanation as `explain`, answered by a larger model hosted on OpenRouter.", "explain", True)
explain_like("deep-study-openrouter", "deep understanding of a concept (hosted model)", "The same deep explanation as `deep-study`, answered by a model hosted on OpenRouter.", "deep_study", True)


def describe_like(name, summary, hosted):
    """Register describe-image or describe-image-openrouter."""
    word = name.replace("-", "_")
    register(
        name,
        summary=summary,
        what="""
        Describes a picture in detail with a model that can read images (alt text, a long description of what is in it).
        With no file it takes the NEWEST screenshot of your screenshot folder (screenshot.dir; "auto" means the Desktop), which is
        handy right after pressing Shift+Command+4. The description is remembered in the README.md of the picture's folder, so the
        same picture is not described twice unless you ask with --refresh.
        """ + ("\n\nHOSTED version: the picture is sent to OpenRouter, so do not use it for anything private." if hosted else "\n\nLOCAL version: the picture stays on your Mac."),
        args={
            "file": "The picture (png or jpg" + (", webp, gif" if hosted else "") + "). The path may contain spaces without quotes. Leave it out to use the newest screenshot.",
            "--refresh": "Ask the model again even if the folder's README.md already has a description of this picture (use it when the old description is poor or the picture changed).",
        },
        gui={"file": f"type `{word} ~/Pictures/a.png` (no file = your newest screenshot).", "--refresh": "none (terminal only)."},
        gui_note=f"`{word}` alone describes your newest screenshot; `{word} PATH` describes that picture. A terminal opens with the answer.",
        examples=[(f"ml {name}", "describes your newest screenshot."), (f"ml {name} ~/Pictures/a.png", "describes that picture."), (f"ml {name} ~/Pictures/a.png --refresh", "forget the remembered description and ask again.")],
        exits="0 described; 1 a problem (no picture found, the model cannot read images, no answer in time).",
        touches="Reads the picture; sends it to " + ("OpenRouter" if hosted else "your local Ollama") + "; writes the description into the README.md of the picture's folder (the cache).",
        needs=(HOSTED_NEEDS + "\nThe model must read pictures: openrouter.vision_model, or `openrouter/free` which picks one." if hosted
               else LOCAL_NEEDS + "\nA vision-capable model: ollama.vision_model (empty = ollama.model, which must then read pictures)."),
        see="docs/llm.md.",
    )


describe_like("describe-image", "describe an image in detail (local model)", False)
describe_like("describe-image-openrouter", "describe an image in detail (hosted model)", True)

register(
    "myollama",
    summary="apply one of your Espanso prompts to your document with Ollama",
    what="""
    Takes one of your Espanso prompts (the triggers like ;pmath or ;pglm kept in prompt.yml and prompt2.yml), puts the text of your
    document (Temporal/document.md by default) after it, sends both to Ollama and streams the answer in the terminal. The answer is also
    saved (myollama.response, by default the same Temporal/document.md, so the next step starts from it).

    Use it to apply your favourite prompts (maths explanation, rewrite, summary...) to whatever text you have just written, without
    copy-pasting into a chat window.
    """,
    args={
        "trigger": "The prompt trigger with or without the `;` (`pmath` or `;pmath`). In a terminal a `;` ends the command, so quote it (`';pmath'`) or leave it out. A wrong name prints suggestions (`Did you mean ...`). Without a trigger use --list.",
        "--file": "Use another document instead of myollama.document (Temporal/document.md).",
        "--model": "Use another Ollama model for this run (default myollama.model, else ollama.model).",
        "--list": "List the prompts you can use (trigger and the start of its text), and say which ones are unusable and why. Nothing is sent.",
        "--show": "Print only the text that WOULD be sent (prompt + document) and send nothing: a safe way to check a prompt before a slow model run.",
    },
    gui={"trigger": "type `myollama ;pmath` (type `myollama pm` to see the matching prompts); Enter runs it in a terminal.", "--file": "none (terminal only).", "--model": "none (terminal only).", "--list": "type `myollama` and the prompts are listed.", "--show": "none (terminal only)."},
    gui_note="`myollama ;pmath` opens a terminal where the prompt and your document go to Ollama and the answer streams.",
    examples=[("ml myollama --list", "all your prompts."), ("ml myollama pmath", "runs ;pmath on Temporal/document.md."), ("ml myollama pmath --file ~/notes.txt", "the same on another file."), ("ml myollama pmath --show", "only prints what would be sent.")],
    exits="0 answered (or listed / shown); 1 unknown prompt, Ollama not answering or timed out (ollama.timeout_seconds).",
    touches="Reads prompt.yml / prompt2.yml (myollama.files) and the document; sends them to local Ollama; WRITES the answer to myollama.response (default Temporal/document.md, overwriting it).",
    needs=LOCAL_NEEDS,
    see="docs/myollama.md.",
)

register(
    "quotes",
    summary="propose quotes for an article, or keep a quote",
    what="""
    Two actions, both working on ONE source: your fortunes file (quotes.fortunes, by default docs/assets/fortunes).

    create: proposes quotes that suit an article (a page of your site) or, with no page, general ones; it WRITES NOTHING. You read them
    and paste the good ones into your article yourself.

    add: appends one quote to the fortunes file in its format (a line with %, the quote, then `    -- Author`). A quote that is already
    there is refused, so you cannot create duplicates.
    """,
    args={
        "action": "create = propose quotes for a page (writes nothing); add = keep a new quote in the fortunes file.",
        "text": "create: the page (.md) the quotes are for, full path or relative to your site; none = general quotes. add: the quote, optionally ending with ` -- Author` (without that, the author is Anonymous). In a terminal quote it if it has special characters.",
        "--author": "add only: the author of the quote (default Anonymous).",
        "--count": "create only: how many quotes to propose (default quotes.count, 3).",
        "--topic": "create only: technology, maths, humor, `auto` (decided from the page, the default of quotes.topic) or '' for any topic.",
    },
    gui={"action": "type `quotes create /path/page.md` or `quotes add THE QUOTE -- Author`.", "text": "the words after create / add.", "--author": "write ` -- Author` at the end of the quote.", "--count": "setting quotes.count.", "--topic": "setting quotes.topic."},
    gui_note="`quotes create PAGE` opens a terminal with proposals; `quotes add The computer was born to solve problems that did not exist before. -- Anonymous` appends it.",
    examples=[("ml quotes create calculus/vectors.md", "three quotes that match the page."), ("ml quotes create --count 5 --topic maths", "five general maths quotes."), ("ml quotes add \"Simplicity is the ultimate sophistication. -- Leonardo\"", "appended to the fortunes file."), ("ml quotes add \"Know thyself\" --author Socrates", "the author with an option.")],
    exits="0 done; 1 a problem (no fortunes file, a quote already there, unreadable page); 2 wrong use.",
    touches="create reads the fortunes file and the page, writes nothing. add APPENDS to the fortunes file (quotes.fortunes).",
    see="docs/quotes.md.",
)

register(
    "daily-briefing",
    summary="your day (calendar, mail, to-do) written by the local model",
    what="""
    Collects your calendar (gog), your inbox (gog) and your to-do file (qmd) and asks the local model to write a short briefing of your day.
    Use --raw to see the raw material without the model, and --save to keep the briefing as a dated Markdown file.
    """,
    args={"--raw": "No model: print what gog and qmd answered, as it is. Fast, and a good way to check that gog and qmd work.", "--save": "Also save the briefing as DATE-briefing.md in briefing.save_folder (or in the current folder when that is empty)."},
    gui={"--raw": "none (terminal only).", "--save": "none (terminal only)."},
    gui_note="Type `daily briefing` (or `briefing`): a terminal prints your day.",
    examples=[("ml daily-briefing", "the briefing written by the model."), ("ml daily-briefing --raw", "calendar, mail and to-do as they are."), ("ml daily-briefing --save", "also writes 2026-12-22-briefing.md.")],
    exits="0 printed; 1 a problem (gog / qmd missing or the model did not answer).",
    touches="Runs the programs named in briefing.gog and briefing.qmd, reads briefing.todo_file, sends the text to local Ollama (unless --raw); --save writes a file.",
    needs="gog and qmd installed and configured; for the written version, Ollama with the model of ollama.model.",
    see="docs/settings.md (section briefing).",
)
