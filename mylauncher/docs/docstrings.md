# docstrings.md — how every function, class and module is documented

A **docstring** is the text in triple quotes right under `def`, `class` or at the top of a file. Python shows it with `help(function)`, editors show it when you hover, and `tests/test_docstrings.py` makes sure none is missing.

## The format (Google style, plain text)
```python
def add_quote(path, text, author=""):
    """Append one quote to the fortunes file and say what was done.

    Args:
        path: the fortunes file (str or Path); a folder means its file named "mine".
        text: the quote; may end with " -- Author".
        author: the author; "" = from `text`, else "Anonymous".

    Returns:
        One line saying what was added, for printing.

    Raises:
        QuotesError: empty quote, a "%" line inside it, or a duplicate.

    Side effects:
        Appends to the file (creates it and its folder if missing). Never changes existing text.

    Example:
        add_quote("fortunes", "Be kind. -- Plato")  ->  "✔ added to fortunes: ..."
    """
```
* **First line**: what it does, imperative, ends with a period. Then a blank line.
* **Args / Returns / Raises / Side effects / Example**: only the ones that apply. A one-line getter needs only the first line.
* **Why** matters as much as what: say why the function exists, what the odd default means, what `""`/`None` mean in a result.
* **Classes**: purpose, how to create and use one, `Attributes:`. `__init__` documents its own `Args:`.
* **Callbacks** (Tk, AppKit, threads): say who calls them and when.
* **Modules**: the top docstring has a "GUIDED TOUR" (what the pieces are, in reading order) and, where it helps, `Used by:` / `Uses:`.
* **Tests**: test methods have a one-line description; helpers and fakes say what they fake and what the fake does **not** reproduce.
* Never put a secret in an example. Examples are not run (no `>>>`), so check them by hand.
* Be honest: if code is odd, say so in a `Note:`; do not describe what you wish it did.
