"""Step 20.52: every module, class, function and method of the program has a docstring (docs/docstrings.md).

The list of what is still undocumented is `tests/docstring_baseline.txt` (one `file::name` per line). The test fails when
  * something NEW has no docstring (write it), or
  * something in the list has been documented (delete its line: the list only shrinks).
Run alone:  python3 -m unittest tests.test_docstrings   (from the project root)  or  cd tests && python3 -m unittest test_docstrings
"""

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "tests" / "docstring_baseline.txt"


def undocumented() -> set:
    """Return the set of `file::name` of every code object without a docstring in cli/, app/, extras/, tools/ and merge_conf.py.

    Returns:
        A set of strings such as "cli/myquotes.py::acceptable"; a missing module docstring is "file::<module>".
    """
    found = set()
    files = [p for d in ("cli", "app", "extras", "tools") for p in (ROOT / d).rglob("*.py")] + [ROOT / "merge_conf.py"]
    for path in files:
        if ".venv" in path.parts or "__pycache__" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        rel = path.relative_to(ROOT).as_posix()
        if not ast.get_docstring(tree):
            found.add(f"{rel}::<module>")
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not ast.get_docstring(node):
                found.add(f"{rel}::{node.name}")
    return found


class Docstrings(unittest.TestCase):
    """Compares the code with the list of known gaps."""

    def baseline(self) -> set:
        """Return the entries of docstring_baseline.txt (comment lines and blank lines ignored)."""
        lines = BASELINE.read_text(encoding="utf-8").splitlines() if BASELINE.exists() else []
        return {line.strip() for line in lines if line.strip() and not line.startswith("#")}

    def test_nothing_new_is_undocumented(self):
        """Checks: new code has docstrings."""
        new = sorted(undocumented() - self.baseline())
        self.assertEqual(new, [], "write a docstring (docs/docstrings.md) for: " + ", ".join(new[:15]))

    def test_the_list_of_gaps_only_shrinks(self):
        """Checks: documented items are removed from the baseline."""
        done = sorted(self.baseline() - undocumented())
        self.assertEqual(done, [], "now documented: delete these lines from tests/docstring_baseline.txt: " + ", ".join(done[:15]))


if __name__ == "__main__":
    unittest.main()
