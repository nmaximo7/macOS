import re
from pathlib import Path

from playwright.sync_api import sync_playwright

# Use a dedicated, persistent Chrome profile
profile_dir = Path.home() / "chrome-youtube-profile"
profile_dir.mkdir(exist_ok=True)

def get_youtube_stats(page: object) -> dict:
    """
    Extract a small, useful summary from the YouTube Studio dashboard:
    - views (last 28 days)
    - current subscribers
    - latest visible comment
    """

    # Give Studio time to finish loading its dashboard cards.
    page.wait_for_load_state("networkidle", timeout=30_000)

    text = page.locator("body").inner_text(timeout=15_000)

    stats = {
        "views_last_28_days": None,
        "current_subscribers": None,
        "latest_comment": None,
    }

    # Views: "Views   602"
    views_match = re.search(
        r"Views\s+(\d[\d.,]*)\s*(?:—)?",
        text,
        re.IGNORECASE,
    )
    if views_match:
        stats["views_last_28_days"] = views_match.group(1)

    # Current subscribers: "Current subscribers\n12"
    subscribers_match = re.search(
        r"Current subscribers\s*\n\s*(\d[\d.,]*)",
        text,
        re.IGNORECASE,
    )
    if subscribers_match:
        stats["current_subscribers"] = subscribers_match.group(1)

    # Latest comment:
    # "@username\n•\n2 weeks ago\nComment text"
    comment_match = re.search(
        r"@\S+\s*•\s*[^\n]+\n([^\n]+)",
        text,
    )
    if comment_match:
        stats["latest_comment"] = comment_match.group(1).strip()

    return stats


def print_youtube_stats(stats: dict) -> None:
    print("YouTube Studio summary")
    print("----------------------")
    print(f"Views, last 28 days: {stats['views_last_28_days']}")
    print(f"Current subscribers: {stats['current_subscribers']}")
    print(f"Latest comment: {stats['latest_comment']}")


with sync_playwright() as p:
    context = p.chromium.launch_persistent_context(
        user_data_dir=str(profile_dir),
        channel="chrome",  # requires Google Chrome installed
        headless=False,
        args=[
            "--disable-blink-features=AutomationControlled",
        ],
    )

    try:
        page = context.pages[0] if context.pages else context.new_page()

        page.goto(
            "https://studio.youtube.com/",
            wait_until="domcontentloaded",
        )

        input("Sign in manually if prompted.\nAfter YouTube Studio has fully loaded, press Enter here...")

        stats = get_youtube_stats(page)
        print_youtube_stats(stats)

        input("\nPress Enter to close...")
    finally:
        context.close()
