# `tests`

Test suite status and coverage for `/Users/nmaximo7/macOS/myPython`.

## Last generated

2026-12-11 15:44 GMT+1 (Europe/Madrid) — generated with `.venv/bin/python -m pytest tests/ -v --tb=short --junitxml=/tmp/pytest-results.xml`.

## Result

| Metric | Value |
| :--- | :--- |
| Tests | **229 passed** |
| Failures | 0 |
| Errors | 0 |
| Skipped | 0 |
| Duration | 0.37 s |
| Python | 3.15.3 (`.venv`) |
| Exit code | 0 |

The full machine-readable result is captured in `/tmp/pytest-results.xml` (JUnit XML).

## Test files (7)

| File | Classes | What it covers |
| :--- | :--- | :--- |
| `tests/test_config.py` | `Helpers`, `Defaults`, `Values`, `ArticleExpansionSettings` | `myconfig.load_settings()`: defaults, value parsing (servers, feeds, tickers, quote sources, OpenRouter settings), validation, read-only settings, tilde expansion |
| `tests/test_expand.py` | `ArticleBody`, `CleanAnswer`, `CompareTexts`, `OutputDir`, `ExpandArticle`, `Prompts`, `CallOpenRouter`, `RetryWhenNoAnswer`, `OpenRouterAnswers` | `content_expand`: article body extraction, answer cleaning, quality-gate warnings/notes, output-folder safety, expansion CLI wiring, OpenRouter retries and error handling, prompt registry (`mymessages`) |
| `tests/test_frontmatter.py` | `SplitAndParse`, `Cleaning`, `YamlText`, `BuildBlocks` | `content_frontmatter`: front-matter splitting/parsing, YAML cleaning/quoting, title/keywords/categories/description cleaning, proposal block ordering, author/featured-image precedence |
| `tests/test_latex.py` | `FixMath`, `ConvertLine` | `content_latex`: `fix_math` marks/idempotency, `<sup>`/`<sub>` → LaTeX, Greek letters, function names, exponents, display-block handling |
| `tests/test_paths.py` | `FindPage`, `MainExitCodes`, `LocalFileFor`, `FindLatestPage`, `NoPageGiven`, `ExpandStep`, `HowToFix` | `content_creation`: page finding (relative, bundle, latest), exit codes 0/1/2, crash isolation, URL-to-local-file mapping, expand step wiring |
| `tests/test_quotes.py` | `ParseFortunes`, `AsFortune`, `ResolveTopic`, `DailyQuote`, `UtilSelectQuote` | `content_quotes`: fortune parsing, quote ranking/selection, topic resolution, daily-quote fallback, `util.select_quote` no longer depends on the `quote` package |
| `tests/test_urls.py` | `ContentUrlPath`, `PageUrl`, `FrontMatterHelpers`, `UrlText`, `ScanPage` | `content_urls`: URL path derivation (bundles, slugs, percent-encoding), `page_url`, front-matter helpers (`front_len`, `read_lines`), URL scanning from Markdown/HTML |

## Running locally

```bash
cd /Users/nmaximo7/macOS/myPython
.venv/bin/python -m pytest tests/
```

No network, no Ollama, no Hugo, no real `.env`: every test builds throw-away sites in temporary folders or sets environment variables. Your real `.env` is never read.

## CI

`.github/workflows/tests.yml` at the top of the `macOS` repo runs `pytest` on Ubuntu (Python 3.12) on every push touching `myPython/**` or the workflow file. Docs here live in `docs/`; do not confuse `.github/` (CI config) with the project docs.
