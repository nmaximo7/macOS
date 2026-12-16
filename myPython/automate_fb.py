from pathlib import Path

from playwright.sync_api import sync_playwright

profile_dir = Path.home() / "playwright-youtube-profile"

with sync_playwright() as p:
    context = p.chromium.launch_persistent_context(
        user_data_dir=str(profile_dir),
        channel="chrome",
        headless=False,
    )

    try:
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://studio.youtube.com/", wait_until="domcontentloaded")

        input(
            "Sign in if needed, then navigate to Analytics or Comments. "
            "Press Enter here when the page is ready..."
        )

        page_text = page.locator("body").inner_text(timeout=15_000)
        print("\n--- Visible YouTube Studio page text ---\n")
        print(page_text[:20_000])

        input("\nPress Enter to close...")
    finally:
        context.close()
