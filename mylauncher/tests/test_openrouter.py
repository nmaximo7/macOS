"""Step 20.45: explain_openrouter, deep_study_openrouter, describe_image_openrouter (myopenrouter.py). No network: a fake `opener` returns canned server-sent events."""

import contextlib
import dataclasses
import io
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import support  # noqa: F401  (puts cli/ on sys.path)
import myassistant
import myconfig
import mylauncher as M
import myopenrouter as R
from mytypes import ConfigError

KEY = "sk-or-v1-THE-SECRET-VALUE-0123456789"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32


def sse(*texts, model="vendor/free-model:free", comment=True, done=True):
    r"""Build the lines of a fake OpenRouter streaming (server-sent events) answer.

    Args:
        *texts: one text piece per "data:" chunk, e.g. "Hello ", "world".
        model: model name put in every chunk (default "vendor/free-model:free").
        comment: True (default) starts with the ": OPENROUTER PROCESSING" keep-alive comment the real service sends.
        done: True (default) ends with "data: [DONE]"; False simulates a stream cut off early.

    Returns:
        list of bytes lines, as an HTTP response would be iterated.

    Example:
        sse("Hi") -> [b": OPENROUTER PROCESSING\n", b"\n", b'data: {...}\n', b"\n", b"data: [DONE]\n", b"\n"]
    """
    lines = [b": OPENROUTER PROCESSING\n", b"\n"] if comment else []
    for text in texts:
        chunk = {"model": model, "choices": [{"delta": {"content": text}}]}
        lines += [b"data: " + json.dumps(chunk).encode() + b"\n", b"\n"]
    if done:
        lines += [b"data: [DONE]\n", b"\n"]
    return lines


class Response:
    """Fake HTTP response usable in a `with` block; iterating it yields the given byte lines."""
    def __init__(self, lines):
        """Store the lines. Args: lines: list of bytes lines (see sse())."""
        self.lines = lines

    def __enter__(self):
        """Enter the `with`: return an iterator over the lines (the real response would be the stream itself)."""
        return iter(self.lines)

    def __exit__(self, *exc):
        """Leave the `with`: nothing to close. Returns False so exceptions are not swallowed."""
        return False


class Opener:
    """Answers each call with the next item: a list of lines, or an exception to raise. Remembers the requests (never prints the key)."""

    def __init__(self, *answers):
        """Store the answers. Args: *answers: each is a list of bytes lines (success) or an exception object to raise, used in order."""
        self.answers, self.requests = list(answers), []

    def __call__(self, request, timeout=None):
        """Act like urllib's urlopen: record the call and return or raise the next answer.

        Args:
            request: the urllib Request (tests read its headers and body).
            timeout: seconds, recorded only (no waiting happens).

        Returns:
            A Response wrapping the next answer's lines.

        Raises:
            The next answer, if it is an exception (e.g. an HTTPError); IndexError when more calls are made than answers.
        """
        self.requests.append((request, timeout))
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return Response(answer)


def http_error(code, message="boom"):
    """Build an urllib HTTPError like the OpenRouter API would raise.

    Args:
        code: HTTP status, e.g. 401 or 429.
        message: text placed in the JSON error body (default "boom").

    Returns:
        urllib.error.HTTPError (not raised here) with a JSON body {"error": {"message": message}}.
    """
    body = io.BytesIO(json.dumps({"error": {"message": message}}).encode())
    return urllib.error.HTTPError(R.API_URL, code, "x", {}, body)


def keychain_runner(key=KEY):
    """Make a fake runner for the macOS `security` command (Keychain lookup).

    Args:
        key: the API key the "Keychain" holds (default KEY); None or "" means it is not stored (exit code 44).

    Returns:
        A function runner(cmd) that asserts cmd[0] == "security" and returns a namespace(returncode, stdout, stderr).
    """
    def runner(cmd):
        """Fake `security find-generic-password`: answer with the stored key (plus newline), or exit code 44 when there is none."""
        assert cmd[0] == "security"
        return SimpleNamespace(returncode=0 if key else 44, stdout=(key + "\n") if key else "", stderr="")
    return runner


class Base(unittest.TestCase):
    """Shared setup for the OpenRouter tests: temp folder, the real shipped config pointed at the shared prompts file, and a list of recorded sleeps."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.config = myconfig.load_config(support.REAL_CONFIG)
        self.config = dataclasses.replace(self.config, openrouter_prompts=support.ROOT / "conf" / "prompts.json", ollama_readme="README.md")
        self.sleeps = []

    def run_ask(self, kind, text, opener, runner=None, **kw):
        """Call R.ask (the OpenRouter command) with the fakes and capture what it prints.

        Args:
            kind: command kind, e.g. "explain" or "describe_image".
            text: the user's text (or the image path).
            opener: fake HTTP opener (see Opener).
            runner: fake Keychain runner; default keychain_runner() holding KEY.
            **kw: extra arguments for R.ask, e.g. refresh=True.

        Returns:
            (exit_code, stdout_text, stderr_text).

        Side effects:
            Retry sleeps are recorded in self.sleeps instead of really waiting.
        """
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(err):
            code = R.ask(self.config, kind, text, out=out, opener=opener, runner=runner or keychain_runner(), sleep=self.sleeps.append, **kw)
        return code, out.getvalue(), err.getvalue()

    def image(self, name="a.png"):
        """Write a tiny fake PNG file (PNG header + padding) in the temp folder.

        Args:
            name: file name (default "a.png").

        Returns:
            Path of the new file.
        """
        path = self.dir / name
        path.write_bytes(PNG)
        return path


class Settings(Base):
    """Tests of "settings" (test_openrouter.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: defaults and the shared prompts file; a bad value is refused with its name; both shipped configurations have the section."""
    def test_defaults_and_the_shared_prompts_file(self):
        """Checks: Defaults and the shared prompts file."""
        c = myconfig.load_config(support.REAL_CONFIG)
        self.assertEqual((c.openrouter_model, c.openrouter_vision_model, c.openrouter_timeout, c.openrouter_max_tokens, c.openrouter_retries),
                         ("openrouter/free", "", 300, 0, 2))
        self.assertEqual(c.openrouter_temperature, 0.7)
        self.assertEqual(c.openrouter_prompts, c.ollama_prompts)  # "" = the same file as the Ollama commands
        self.assertEqual((c.openrouter_keychain_service, c.openrouter_keychain_user), ("justtothepoint-toolkit", "OPENROUTER_API_KEY"))

    def test_a_bad_value_is_refused_with_its_name(self):
        """Checks: A bad value is refused with its name."""
        data = json.loads(support.REAL_CONFIG.read_text(encoding="utf-8"))
        for key, value in (("temperature", 3), ("temperature", True), ("retries", 99), ("timeout_seconds", 1), ("max_tokens", -1), ("model", " ")):
            bad = json.loads(json.dumps(data))
            bad["openrouter"][key] = value
            path = self.dir / "c.json"
            path.write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ConfigError, msg=(key, value)) as raised:
                myconfig.load_config(path)
            self.assertIn("openrouter." + key, str(raised.exception))

    def test_both_shipped_configurations_have_the_section(self):
        """Checks: Both shipped configurations have the section."""
        for folder in ("conf", "defaults"):
            data = json.loads((support.ROOT / folder / "myconfiguration.json").read_text(encoding="utf-8"))
            self.assertEqual(data["openrouter"]["model"], "openrouter/free", folder)
            self.assertNotIn("key", " ".join(data["openrouter"]).lower().replace("keychain", ""))  # no api key field: the key lives in the Keychain


class Key(Base):
    """Tests of "key" (test_openrouter.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: keychain first then environment then a helpful message; not a mac is the same as no keychain; the key goes only in the header and never in any output."""
    def test_keychain_first_then_environment_then_a_helpful_message(self):
        """Checks: Keychain first then environment then a helpful message."""
        self.assertEqual(R.get_key(keychain_runner("kc"), "s", "u", env={"OPENROUTER_API_KEY": "env"}), "kc")
        self.assertEqual(R.get_key(keychain_runner(None), "s", "u", env={"OPENROUTER_API_KEY": " env "}), "env")
        with self.assertRaises(R.RouterError) as raised:
            R.get_key(keychain_runner(None), "s", "OPENROUTER_API_KEY", env={})
        self.assertIn("ml secret-set OPENROUTER_API_KEY", str(raised.exception))

    def test_not_a_mac_is_the_same_as_no_keychain(self):
        """Checks: Not a mac is the same as no keychain."""
        def runner(cmd):
            """Fake runner that behaves as if the `security` program does not exist (not a Mac). Args: cmd: ignored. Raises: FileNotFoundError."""
            raise FileNotFoundError("security")
        self.assertEqual(R.get_key(runner, "s", "u", env={"OPENROUTER_API_KEY": "env"}), "env")

    def test_the_key_goes_only_in_the_header_and_never_in_any_output(self):
        """Checks: The key goes only in the header and never in any output."""
        opener = Opener(sse("hello"))
        code, out, err = self.run_ask("explain", "entropy", opener)
        self.assertEqual(code, 0)
        request = opener.requests[0][0]
        self.assertEqual(request.get_header("Authorization"), f"Bearer {KEY}")
        self.assertNotIn(KEY, out + err + request.data.decode())
        code, out, err = self.run_ask("explain", "entropy", Opener(http_error(401, "bad key")))
        self.assertEqual(code, 1)
        self.assertNotIn(KEY, out + err)
        self.assertIn("ml secret-set OPENROUTER_API_KEY", err)


class Body(Base):
    """Tests of "body" (test_openrouter.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: text body; options are sent only when set; a picture is a data url part; picture problems are messages."""
    def test_text_body(self):
        """Checks: Text body."""
        body = R.payload(self.config, "hello")
        self.assertEqual(body, {"model": "openrouter/free", "messages": [{"role": "user", "content": "hello"}], "stream": True, "temperature": 0.7})

    def test_options_are_sent_only_when_set(self):
        """Checks: Options are sent only when set."""
        config = dataclasses.replace(self.config, openrouter_temperature=None, openrouter_max_tokens=500)
        body = R.payload(config, "hi")
        self.assertNotIn("temperature", body)
        self.assertEqual(body["max_tokens"], 500)

    def test_a_picture_is_a_data_url_part(self):
        """Checks: A picture is a data url part."""
        part = R.image_part(self.image())
        self.assertEqual(part["type"], "image_url")
        self.assertTrue(part["image_url"]["url"].startswith("data:image/png;base64,"))
        body = R.payload(self.config, "describe", part, "vendor/vision")
        self.assertEqual(body["model"], "vendor/vision")
        self.assertEqual([p["type"] for p in body["messages"][0]["content"]], ["text", "image_url"])

    def test_picture_problems_are_messages(self):
        """Checks: Picture problems are messages."""
        with self.assertRaises(R.RouterError):
            R.image_part(self.dir / "missing.png")
        bad = self.dir / "x.heic"
        bad.write_bytes(b"1")
        with self.assertRaises(R.RouterError) as raised:
            R.image_part(bad)
        self.assertIn("sips -s format png", str(raised.exception))


class Streaming(Base):
    """Tests of "streaming" (test_openrouter.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the answer is printed as it arrives and the real model is shown; the prompt of prompts json is used; no topic is a message not a request; a missing key is reported before any request."""
    def test_the_answer_is_printed_as_it_arrives_and_the_real_model_is_shown(self):
        """Checks: The answer is printed as it arrives and the real model is shown."""
        code, out, err = self.run_ask("explain", "entropy", Opener(sse("Entropy ", "is disorder.", model="vendor/chosen:free")))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("Entropy is disorder.", out)
        self.assertIn("answered by vendor/chosen:free", out)
        self.assertIn("(model openrouter/free)", out)
        self.assertNotIn("PROCESSING", out)  # the keep-alive comment is skipped

    def test_the_prompt_of_prompts_json_is_used(self):
        """Checks: The prompt of prompts json is used."""
        opener = Opener(sse("ok"))
        self.run_ask("deep_study", "entropy", opener)
        sent = json.loads(opener.requests[0][0].data)
        self.assertIn("`entropy`", sent["messages"][0]["content"])
        self.assertTrue(sent["stream"])

    def test_no_topic_is_a_message_not_a_request(self):
        """Checks: No topic is a message not a request."""
        opener = Opener()
        code, out, err = self.run_ask("explain", "  ", opener)
        self.assertEqual(code, 1)
        self.assertIn("explain-openrouter", err)
        self.assertEqual(opener.requests, [])

    def test_a_missing_key_is_reported_before_any_request(self):
        """Checks: A missing key is reported before any request."""
        opener = Opener()
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("OPENROUTER_API_KEY", None)
            code, out, err = self.run_ask("explain", "x", opener, runner=keychain_runner(None))
        self.assertEqual(code, 1)
        self.assertIn("No OpenRouter key", err)
        self.assertEqual(opener.requests, [])


class Retries(Base):
    """Tests of "retries" (test_openrouter.py): 7 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: a busy model is asked again with growing pauses; a wrong key or no credits is not retried; the hints for 402 and 429; an empty answer is retried then reported."""
    def test_a_busy_model_is_asked_again_with_growing_pauses(self):
        """Checks: A busy model is asked again with growing pauses."""
        opener = Opener(http_error(429), http_error(503), sse("finally"))
        code, out, err = self.run_ask("explain", "x", opener)
        self.assertEqual(code, 0)
        self.assertEqual(self.sleeps, [3, 6])
        self.assertEqual(len(opener.requests), 3)
        self.assertIn("finally", out)
        self.assertIn("trying again in 3 s, 1/2", out)

    def test_a_wrong_key_or_no_credits_is_not_retried(self):
        """Checks: A wrong key or no credits is not retried."""
        for code in (401, 402, 400):
            opener = Opener(http_error(code), sse("never"))
            self.assertEqual(self.run_ask("explain", "x", opener)[0], 1)
            self.assertEqual(len(opener.requests), 1, code)
        self.assertEqual(self.sleeps, [])

    def test_the_hints_for_402_and_429(self):
        """Checks: The hints for 402 and 429."""
        self.assertIn("no credits", R.error_text(http_error(402)))
        self.assertIn("rate limit", R.error_text(http_error(429)))

    def test_an_empty_answer_is_retried_then_reported(self):
        """Checks: An empty answer is retried then reported."""
        opener = Opener(sse(""), sse(" "), sse(""))
        code, out, err = self.run_ask("explain", "x", opener)
        self.assertEqual(code, 1)
        self.assertIn("EMPTY answer", err)
        self.assertEqual(len(opener.requests), 3)  # 1 + retries(2)

    def test_an_error_in_the_middle_of_the_stream_before_any_text_is_retried(self):
        """Checks: An error in the middle of the stream before any text is retried."""
        error = [b'data: {"error": {"message": "Provider returned error"}, "choices": [{"finish_reason": "error"}]}\n']
        code, out, err = self.run_ask("explain", "x", Opener(error, sse("fine")))
        self.assertEqual(code, 0)
        self.assertIn("fine", out)

    def test_a_network_problem_is_retried_then_reported(self):
        """Checks: A network problem is retried then reported."""
        opener = Opener(urllib.error.URLError(ConnectionError("down")), urllib.error.URLError(ConnectionError("down")), urllib.error.URLError(ConnectionError("down")))
        code, out, err = self.run_ask("explain", "x", opener)
        self.assertEqual(code, 1)
        self.assertIn("Could not reach openrouter.ai", err)

    def test_retries_zero_means_one_request(self):
        """Checks: Retries zero means one request."""
        self.config = dataclasses.replace(self.config, openrouter_retries=0)
        opener = Opener(http_error(503), sse("x"))
        self.assertEqual(self.run_ask("explain", "x", opener)[0], 1)
        self.assertEqual(len(opener.requests), 1)


class Describe(Base):
    """Tests of "describe" (test_openrouter.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: describe sends the picture to the vision model and remembers the answer; the second time comes from the readme without a request; a description by ollama is not taken for an openrouter one; thinking blocks are not saved in the readme."""
    def test_describe_sends_the_picture_to_the_vision_model_and_remembers_the_answer(self):
        """Checks: Describe sends the picture to the vision model and remembers the answer."""
        image = self.image()
        self.config = dataclasses.replace(self.config, openrouter_vision_model="vendor/vision:free")
        opener = Opener(sse("A tiny test image."))
        code, out, err = self.run_ask("describe_image", str(image), opener)
        self.assertEqual((code, err), (0, ""))
        sent = json.loads(opener.requests[0][0].data)
        self.assertEqual(sent["model"], "vendor/vision:free")
        self.assertEqual(sent["messages"][0]["content"][1]["type"], "image_url")
        readme = (self.dir / "README.md").read_text(encoding="utf-8")
        self.assertIn("A tiny test image.", readme)
        self.assertIn("openrouter:vendor/vision:free", readme)

    def test_the_second_time_comes_from_the_readme_without_a_request(self):
        """Checks: The second time comes from the readme without a request."""
        image = self.image()
        self.run_ask("describe_image", str(image), Opener(sse("First answer.")))
        opener = Opener()
        code, out, err = self.run_ask("describe_image", str(image), opener)
        self.assertEqual(code, 0)
        self.assertIn("First answer.", out)
        self.assertEqual(opener.requests, [])
        again = Opener(sse("Second answer."))
        self.run_ask("describe_image", str(image), again, refresh=True)
        self.assertEqual(len(again.requests), 1)

    def test_a_description_by_ollama_is_not_taken_for_an_openrouter_one(self):
        """Checks: A description by ollama is not taken for an openrouter one."""
        image = self.image()
        import myreadme
        myreadme.write(self.dir, "README.md", {image.name: "From Ollama."}, "qwen3.8:27b", image.stat().st_mtime + 5)
        opener = Opener(sse("From OpenRouter."))
        code, out, err = self.run_ask("describe_image", str(image), opener)
        self.assertEqual(len(opener.requests), 1)
        self.assertIn("From OpenRouter.", out)

    def test_thinking_blocks_are_not_saved_in_the_readme(self):
        """Checks: Thinking blocks are not saved in the readme."""
        image = self.image()
        self.run_ask("describe_image", str(image), Opener(sse("<think>hmm</think>A dog.")))
        readme = (self.dir / "README.md").read_text(encoding="utf-8")
        self.assertIn("A dog.", readme)
        self.assertNotIn("hmm", readme)


class Launcher(Base):
    """Tests of "launcher" (test_openrouter.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: rows in the launcher; the plain commands still use ollama; the words are tool words; the commands run with a fake opener."""
    def test_rows_in_the_launcher(self):
        """Checks: Rows in the launcher."""
        rows = M.tool_items(self.config, "explain_openrouter", "entropy")
        self.assertEqual(len(rows), 1)
        self.assertIn("explain-openrouter", rows[0].target)
        self.assertIn("OpenRouter", rows[0].subtitle)
        self.assertEqual(rows[0].complete, "explain_openrouter entropy")
        rows = M.tool_items(self.config, "deep-study-openrouter", "entropy")
        self.assertIn("deep-study-openrouter", rows[0].target)
        image = self.image()
        rows = M.tool_items(self.config, "describe_image_openrouter", str(image))
        self.assertIn("describe-image-openrouter", rows[0].target)
        self.assertIn(self.config.openrouter_model, rows[0].subtitle)

    def test_the_plain_commands_still_use_ollama(self):
        """Checks: The plain commands still use ollama."""
        row = M.tool_items(self.config, "explain", "entropy")[0]
        self.assertIn(self.config.ollama_model, row.subtitle)
        self.assertTrue(row.target.endswith("explain -- entropy") or "explain-openrouter" not in row.target)

    def test_the_words_are_tool_words(self):
        """Checks: The words are tool words."""
        for word in ("explain_openrouter", "explain-openrouter", "deep_study_openrouter", "describe-image-openrouter"):
            self.assertIn(word, M.TOOL_WORDS)
            mode, length = M.detect_mode(self.config, f"{word} entropy")
            self.assertEqual((mode, length), ("tool", len(word)))

    def test_the_commands_run_with_a_fake_opener(self):
        """Checks: The commands run with a fake opener."""
        out, err = io.StringIO(), io.StringIO()
        args = SimpleNamespace(topic=["quantum", "entanglement"])
        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": KEY}), contextlib.redirect_stdout(out):
            # a fake runner: "no such Keychain item" (exit 44), so the key comes from the environment and the REAL `security` is never run
            not_in_keychain = lambda command, input_text=None: SimpleNamespace(returncode=44, stdout="", stderr="not found")  # noqa: E731
            code = M.cmd_explain_openrouter(args, self.config, sleep=lambda s: None, opener=Opener(sse("Spooky.")), runner=not_in_keychain)
        self.assertIn("Spooky.", out.getvalue())
        self.assertIn(code, (0,))

    def test_cli_names_and_aliases(self):
        """Checks: Cli names and aliases."""
        parser = M.make_parser()
        for name in ("explain-openrouter", "explain_openrouter", "deep-study-openrouter", "describe-image-openrouter", "describe_image_openrouter"):
            self.assertIsNotNone(parser.parse_args([name, "x"]).func, name)

    def test_the_catalog_and_the_docs_know_them(self):
        """Checks: The catalog and the docs know them."""
        import mycatalog
        words = mycatalog.words(self.config)
        for word in ("explain_openrouter", "deep_study_openrouter", "describe_image_openrouter", "explain-openrouter"):
            self.assertIn(word, words)
        llm = (support.ROOT / "docs" / "llm.md").read_text(encoding="utf-8")
        for needle in ("explain_openrouter", "deep_study_openrouter", "describe_image_openrouter", "ml explain-openrouter", "openrouter.model", "ml secret-set OPENROUTER_API_KEY",
                       "prompts.json", "ollama.model", "ollama.vision_model", "openrouter/free", "Keychain", "justtothepoint-toolkit"):
            self.assertIn(needle, llm, needle)
        self.assertNotIn("sk-or-", llm)  # never an example key that looks real


if __name__ == "__main__":
    unittest.main()
