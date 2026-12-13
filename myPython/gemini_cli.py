import json
import subprocess
from pathlib import Path


def run_antigravity(
    prompt: str,
    workspace: str = "/Users/nmaximo7/macOS/myPython",
    mode: str = "plan",
    model: str | None = None,
) -> dict:
    workspace_path = str(Path(workspace).resolve())
    cmd = [
        "agy",
        "--output-format",
        "json",
        "--mode",
        mode,
        "--add-dir",
        workspace_path,
        "--print-timeout",
        "5m",
    ]
    if model:
        cmd.extend(["--model", model])

    # -p must be the final flag
    cmd.extend(["-p", prompt])

    try:
        result = subprocess.run(
            cmd,
            cwd=workspace_path,
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Antigravity CLI failed (exit {e.returncode}): {e.stderr.strip()}") from e

    return json.loads(result.stdout)


if __name__ == "__main__":
    output = run_antigravity(
        prompt="Inspect myPython/ and document the code using the skill located in /Users/nmaximo7/macOS/claude/skills/docs_agent/SKILL.md",
        mode="plan",
        workspace="/Users/nmaximo7/macOS/myPython/",
    )
    print("Status:", output.get("status"))
    print("Conversation ID:", output.get("conversation_id"))
    print(output.get("response"))
