# =====================================================================
# IMPORTS
# In Python, we "import" modules (toolkits) that give us extra abilities
# beyond basic math and text manipulation.
# =====================================================================

# 'subprocess' allows Python to run other programs on your computer,
# just like you would type commands into a Terminal or Command Prompt.
import subprocess

# 'shutil' stands for "shell utilities". It helps with file operations
# and finding out if certain programs are installed on your computer.
import shutil

# 'pathlib' is the modern Python toolkit for working with file and folder
# paths across different operating systems (Mac, Windows, Linux).
from pathlib import Path


# =====================================================================
# CUSTOM ERROR DEFINITION
# =====================================================================


# Here we create a custom error type called 'MfluxGenerationError'.
# By putting '(RuntimeError)' in parentheses, we tell Python that our
# new error is a specific category of a standard 'RuntimeError'.
# Making a custom error makes it easier to know *exactly* what went wrong later.
class MfluxGenerationError(RuntimeError):
    # Triple quotes create a "docstring" – an official description of what
    # this class or function does.
    """Raised when mflux fails, with the underlying stderr preserved."""

    # 'pass' is a keyword that means "do nothing". We use it here because
    # we don't need to add any special code to our custom error;
    # inheriting behavior from 'RuntimeError' is enough.
    pass


# =====================================================================
# MAIN FUNCTION DEFINITION
# =====================================================================


# 'def' starts a function definition named 'generate_image'.
# Inside the parentheses are the "parameters" (inputs) the function accepts.
#
# Notice the format: `parameter_name: data_type = default_value`
# - `: str`, `: int`, `: float`, `: bool` are "Type Hints". They tell the
#   programmer what kind of data is expected (text, whole number, decimal, True/False).
# - `= "output.png"` is a default value. If you don't provide this input when
#   calling the function, Python will automatically use this default.
def generate_image(
    prompt: str,  # Required: The text description of the image you want.
    output_path: str = "output.png",  # Optional: Where to save the image file.
    model: str = "flux2-klein-9b",  # Optional: Which AI model to use.
    quantize: int = 8,  # Optional: Compression level (8-bit saves memory).
    low_ram: bool = True,  # Optional: Whether to use low-memory mode (True/False).
    steps: int = 4,  # Optional: How many passes the AI takes to draw the image.
    guidance: float = 1.0,  # Optional: How strictly the AI follows your prompt (decimal).
    width: int = 1280,  # Optional: Image width in pixels.
    height: int = 720,  # Optional: Image height in pixels.
    seed: int | None = 42,  # Optional: A number to make randomness repeatable.
    # `int | None` means it can be a whole number OR 'None' (empty).
) -> Path:  # `-> Path` is a type hint saying this function will return a 'Path' object at the end.

    # -----------------------------------------------------------------
    # STEP 1: Check if the required tool is actually installed
    # -----------------------------------------------------------------

    # `shutil.which()` looks at your computer's "PATH" to see if the command "mflux-generate-flux2" exists.
    # If it returns `None`, the program isn't installed (or can't be found).
    if shutil.which("mflux-generate-flux2") is None:
        # `raise` immediately stops the function and triggers our custom error
        # with a helpful message telling the user how to fix the problem.
        # Note: Python automatically joins strings that are next to each other on separate lines.
        raise MfluxGenerationError(
            "mflux-generate-flux2 not found on PATH. Install with `uv tool install mflux` or `pip install mflux`."
        )

    # -----------------------------------------------------------------
    # STEP 2: Build the terminal command as a Python list
    # -----------------------------------------------------------------

    # When using `subprocess` to run a terminal command, it wants the command
    # broken up into a list of individual words (strings), inside square brackets `[]`.
    #
    # IMPORTANT: Terminal commands only understand text (strings). Because inputs
    # like `quantize`, `steps`, and `width` are numbers (`int` or `float`), we must
    # wrap them in `str()` to convert them into text before putting them in the list.
    cmd = [
        "mflux-generate-flux2",
        "--model",
        model,
        "--quantize",
        str(quantize),
        "--steps",
        str(steps),
        "--guidance",
        str(guidance),
        "--width",
        str(width),
        "--height",
        str(height),
        "--prompt",
        prompt,
        "--output",
        output_path,
    ]

    # If `low_ram` is True, we need to add the "--low-ram" flag to our command list.
    if low_ram:
        # `.insert(3, ...)` puts "--low-ram" at position 3 in the list (right after `model`).
        # Remember, Python (as many other programming languages) counts list positions starting from 0!
        # Position 0: "mflux-generate-flux2", 1: "--model", 2: model, 3: "--low-ram"
        cmd.insert(3, "--low-ram")

    # If the user provided a `seed` (meaning it is not `None`), we add it to the command.
    if seed is not None:
        # `.extend()` adds multiple items to the very end of our `cmd` list.
        cmd.extend(["--seed", str(seed)])

    # -----------------------------------------------------------------
    # STEP 3: Run the command and watch out for errors
    # -----------------------------------------------------------------

    # `try:` starts an error-handling block. Python will attempt to run the code
    # inside the `try` block. If it crashes, instead of stopping the whole program,
    # Python jumps down to the `except` block to handle the crash gracefully.
    try:
        # `subprocess.run()` actually executes our command list in the background.
        # - `cmd`: The list of command words we have already built.
        # - `check=True`: Tells Python to **automatically trigger an error** (`CalledProcessError`)
        #                 if the command fails (returns a non-zero exit code).
        # - `capture_output=True`: Tells Python to record whatever text the program prints out,
        #                          so we can read its error messages if it fails.
        # - `text=True`: Tells Python to decode that recorded output as normal readable text
        #                (strings) instead of raw computer bytes.
        subprocess.run(cmd, check=True, capture_output=True, text=True)

    # If `subprocess.run` fails (because of `check=True`), Python catches the
    # `CalledProcessError` here and names the error object `exc` (short for exception)
    # so we can inspect it.
    except subprocess.CalledProcessError as exc:
        # Command-line programs print normal messages to `stdout` (standard output)
        # and error messages to `stderr` (standard error).
        # Here, we grab the error text from `exc.stderr`.
        # The `or ""` is a safety trick (defensive programming): if `exc.stderr` is `None` (empty),
        # it falls back to an empty string `""` so our text searches below don't crash.
        stderr = exc.stderr or ""

        # --- Error Diagnosis 1: Hugging Face Permission Issue ---
        # We check if the phrase "Cannot access gated repo" is in the error text,
        # OR if the word "gated" is in a lowercase version (`.lower()`) of the error text.
        if "Cannot access gated repo" in stderr or "gated" in stderr.lower():
            # An 'f-string' (`f"..."`) lets us insert variables directly into text
            # using curly braces, like `{model}`.
            # `from exc` attaches the original technical error to our friendly custom error,
            # preserving the full history of what went wrong for debugging.
            raise MfluxGenerationError(
                f"Model '{model}' is gated on Hugging Face. "
                "Open the model page in a browser, log in, and click "
                "'Agree and access repository'. Then run `hf auth login`. "
                "Token login alone does not satisfy the gate."
            ) from exc

        # --- Error Diagnosis 2: Not Enough Computer Memory (RAM/VRAM) ---
        # We check if the error message complains about "memory".
        if "out of memory" in stderr.lower() or "memory" in stderr.lower():
            raise MfluxGenerationError(
                "mflux ran out of memory. Try --quantize 4, --low-ram, "
                "--vae-tiling, a smaller model (4B), or a smaller resolution."
            ) from exc

        # --- Error Diagnosis 3: Anything else ---
        # If it failed for some other unknown reason, we raise our custom error
        # and show the program's exit code (`exc.returncode`) along with the
        # last 2000 characters of the error message (`stderr[-2000:]`).
        # Slicing with `[-2000:]` prevents dumping a massive wall of text to the screen.
        raise MfluxGenerationError(f"mflux failed with exit code {exc.returncode}:\n{stderr[-2000:]}") from exc

    # -----------------------------------------------------------------
    # STEP 4: Verify the output file actually exists and isn't broken
    # -----------------------------------------------------------------

    # Convert the text string `output_path` (e.g., "output.png") into a
    # smart `Path` object, which has built-in tools for checking files.
    out = Path(output_path)

    # Sometimes a command-line tool claims it succeeded, but silently failed to
    # write the file. Here we double-check two things:
    # 1. `not out.exists()`: Did the file fail to appear on the hard drive?
    # 2. `out.stat().st_size == 0`: Does the file exist, but its size is 0 bytes (empty)?
    if not out.exists() or out.stat().st_size == 0:
        raise MfluxGenerationError(f"mflux exited successfully but '{output_path}' is missing or empty.")

    # -----------------------------------------------------------------
    # STEP 5: Success! Return the result
    # -----------------------------------------------------------------

    # Everything worked! Send the `Path` object pointing to the new image
    # back to whatever part of the program called this function.
    return out

if __name__ == "__main__":
    prompt = (
        "Cinematic wide shot of Jesus teaching a crowd by the shore of the Sea of Galilee, "
        "golden hour sunlight, wooden fishing boats in the background, natural linen robes, "
        "35mm film grain, reverent atmosphere, realistic lighting and textures"
    )
    generate_image(prompt, "output.png")
