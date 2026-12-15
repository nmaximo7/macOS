"""make_emoji_data.py - builds cli/emoji_data.json (the emoji the `emoji` command searches). You do NOT need to run this: the result is shipped.

Why a generator at all: Python has no list of emoji with categories. What we do have is
  * `unicodedata.name()`  -> the official name of a character ("BRAIN", "SMILING FACE WITH SMILING EYES");
  * Node's regular expressions (`\\p{Emoji}`, `Intl.DisplayNames`) -> which characters ARE emoji and the country names for the flags.
tools/dump_emoji.mjs (run with node) writes dump.json; this script reads it, gives every emoji a category by code-point ranges
(an approximation of the Unicode groups: a few emoji may sit in a neighbouring category) and writes the JSON.

    node tools/dump_emoji.mjs > /tmp/dump.json
    python3 tools/make_emoji_data.py /tmp/dump.json > cli/emoji_data.json

Only single-character emoji and country flags are included (no skin tones, no families: those are several characters glued together).
Each entry is [emoji, name, category, extra search words].

GUIDED READING (top to bottom):
  R(...)            a tiny helper: R((0x1F600, 0x1F644), 0x1F917) = the SET of code points 1F600..1F644 plus 1F917. A `set` answers
                    "is this number in it?" instantly. Hex numbers (0x...) are how Unicode charts list code points.
  SMILEYS ... FLAGS_SINGLE   one set per category: the "category by code-point ranges" approximation described above.
  ORDER             the list of (category, set) pairs, tried in order: the FIRST category that contains the code point wins.
  ALIASES           {emoji: "words people say"}: what the official name does not tell ("lol", "pray", "thanks").
  main()            for every code point of the dump: official name (unicodedata.name) -> category -> add "VS16" when the
                    emoji is not drawn as an emoji by default -> one row; then add the flags; sort by category; print JSON.
`for ... else:` (in main) is a Python feature that is often surprising: the `else` block runs only if the loop finished WITHOUT `break`,
i.e. "no category claimed this code point", so it falls back to "smileys" for U+1F600-1F64F (else "objects").
To improve a category: add the code point to the right set (and remove it from the wrong one), re-run the two commands above.
"""
import json
import sys
import unicodedata

def R(*ranges):
    """Build a set of code points.

    Args:
        *ranges: integers, or (first, last) tuples meaning an inclusive range.

    Returns:
        The set of all the code points named.

    Example:
        R((1, 3), 7) -> {1, 2, 3, 7}
    """
    out = set()
    for r in ranges:
        if isinstance(r, tuple):
            out.update(range(r[0], r[1] + 1))
        else:
            out.add(r)
    return out

SMILEYS = R((0x1F600, 0x1F644), (0x1F910, 0x1F915), 0x1F917, (0x1F920, 0x1F925), (0x1F927, 0x1F92F), (0x1F970, 0x1F976), (0x1F978, 0x1F97A), 0x1F9D0,
            (0x1FAE0, 0x1FAE8), 0x263A, 0x2639, 0x2620, 0x1F47B, (0x1F47D, 0x1F480), 0x1F4A9, 0x1F916, (0x1F648, 0x1F64A), 0x2763, 0x2764, 0x1F48B, 0x1F48C,
            (0x1F493, 0x1F49F), 0x1F5A4, 0x1F90D, 0x1F90E, 0x1F9E1, 0x1F4A2, 0x1F4A3, 0x1F4A5, 0x1F4A6, 0x1F4A8, 0x1F4AB, 0x1F4AC, 0x1F4AD, 0x1F4A4, 0x1F4AF,
            0x1F5E8, 0x1F5EF, 0x1F573, 0x1F5E3, 0x1F479, 0x1F47A)
PEOPLE = R((0x1F440, 0x1F450), 0x1F44A, 0x1F485, 0x1F486, 0x1F487, 0x1F463, 0x1F464, 0x1F465, (0x1F466, 0x1F478), 0x1F47C, 0x1F481, 0x1F482, 0x1F483, (0x1F645, 0x1F64F),
           0x1F6B6, 0x1F3C3, 0x1F3C2, 0x1F3C4, 0x1F3C7, (0x1F3CA, 0x1F3CC), 0x1F6A3, 0x1F6B4, 0x1F6B5, 0x1F6C0, 0x1F6CC, 0x1F574, 0x1F575, 0x1F57A, 0x1F590, 0x1F595, 0x1F596,
           (0x1F91A, 0x1F91F), 0x1F926, (0x1F930, 0x1F939), (0x1F93C, 0x1F93E), (0x1F9B0, 0x1F9B3), (0x1F9B4, 0x1F9B7), 0x1F9B8, 0x1F9B9, 0x1F9BB, (0x1F9CD, 0x1F9CF),
           (0x1F9D1, 0x1F9DF), 0x1F9E0, 0x261D, (0x270A, 0x270D), 0x1F4AA, (0x1FAC0, 0x1FAC5), (0x1FAF0, 0x1FAF8), 0x1F441, 0x26F9, 0x1F9BE, 0x1F9BF, 0x1F9BC, 0x1F46A, 0x1F48F, 0x1F491)
FOOD = R((0x1F345, 0x1F37F), (0x1F32D, 0x1F330), 0x1F336, 0x1F32F, (0x1F950, 0x1F96F), (0x1F9C0, 0x1F9CB), (0x1FAD0, 0x1FADB), 0x2615, 0x1F942, 0x1F943, 0x1F944, 0x1F3FA, 0x1F374, 0x1F9AA, 0x1F382)
ANIMALS = R((0x1F400, 0x1F43F), (0x1F331, 0x1F335), (0x1F337, 0x1F344), (0x1F980, 0x1F9A9), 0x1F9AB, 0x1F9AC, 0x1F9AD, 0x1F9A4, 0x1F9A5, 0x1F490, 0x1F4AE, 0x1F3F5, 0x1F940, 0x2618, 0x1F577, 0x1F578,
            0x1F54A, (0x1FAB0, 0x1FABF), 0x1F9A0)
TRAVEL = R((0x1F30D, 0x1F32C), (0x1F3D4, 0x1F3DF), (0x1F3E0, 0x1F3F0), (0x1F680, 0x1F6A2), (0x1F6A4, 0x1F6A9), 0x1F6AA, (0x1F6E2, 0x1F6E5), 0x1F6E9, 0x1F6EB, 0x1F6EC, 0x1F6F0, 0x1F6F3,
           (0x1F6F4, 0x1F6FC), 0x1F5FA, (0x1F5FB, 0x1F5FF), 0x1F488, 0x1F3A0, 0x1F3A1, 0x1F3A2, 0x1F3AA, (0x1F550, 0x1F567), 0x1F570, 0x2600, 0x2601, 0x2603, 0x2604, 0x2614, 0x2668, 0x2693, 0x26A1,
           0x26C4, 0x26C5, 0x26C8, 0x26E9, 0x26EA, (0x26F0, 0x26F5), 0x26FA, 0x26FD, 0x2708, 0x2744, 0x231A, 0x231B, 0x23F0, 0x23F1, 0x23F2, 0x23F3, 0x2B50, 0x1F525, 0x1F31F, 0x1F320, 0x1F6D5, 0x1F6D6, 0x1F6D7,
           0x1F6DD, 0x1F6DE, 0x1F6DF, 0x1F3D7, 0x2602, 0x1F321, 0x1F5FD, 0x1F6D1, 0x26F1, (0x1F300, 0x1F320), 0x1F3CD, 0x1F3CE, 0x1F492)
ACTIVITIES = R((0x1F383, 0x1F393), (0x1F3A3, 0x1F3A9), (0x1F3AB, 0x1F3AF), (0x1F3B0, 0x1F3B4), (0x1F3BD, 0x1F3C1), 0x1F3C5, 0x1F3C6, 0x1F3C8, 0x1F3C9, (0x1F3CF, 0x1F3D3), 0x1F3F8, 0x1F3F9, 0x1F93F, 0x1F945,
               (0x1F947, 0x1F94F), 0x1F9E8, 0x1F9E9, 0x1F9FF, 0x26BD, 0x26BE, 0x26F3, 0x26F7, 0x26F8, 0x1F004, 0x1F0CF, 0x2660, 0x2663, 0x2665, 0x2666, 0x2728, 0x1F3A8, 0x1F9F8, 0x1FA80, 0x1FA81, 0x1FA84, 0x1FA85, 0x1FA86,
               0x1F380, 0x1F381, 0x1F3AA, 0x1F52E, 0x1F3EE, 0x1F9E7, 0x1F3B5)
SYMBOLS = R((0x1F500, 0x1F506), (0x1F518, 0x1F524), (0x1F52F, 0x1F53D), (0x2648, 0x2653), (0x2194, 0x2199), 0x21A9, 0x21AA, 0x2B05, 0x2B06, 0x2B07, 0x2934, 0x2935, (0x23E9, 0x23EC), 0x23CF, 0x23ED, 0x23EE, 0x23EF,
            0x23F8, 0x23F9, 0x23FA, 0x2705, 0x274C, 0x274E, (0x2753, 0x2755), 0x2757, (0x2795, 0x2797), 0x27B0, 0x27BF, 0x2B55, 0x2B1B, 0x2B1C, 0x25AA, 0x25AB, 0x25B6, 0x25C0, (0x25FB, 0x25FE), 0x2611, 0x2622, 0x2623,
            (0x262E, 0x2638), 0x262A, 0x2626, 0x267B, 0x267E, 0x267F, 0x2640, 0x2642, 0x2695, 0x269B, 0x269C, 0x26A0, 0x26A7, 0x26AA, 0x26AB, 0x26CE, 0x26D4, 0x2716, 0x2721, 0x2733, 0x2734, 0x2747, 0x3030, 0x303D, 0x3297,
            0x3299, 0x1F170, 0x1F171, 0x1F17E, 0x1F17F, 0x1F18E, (0x1F191, 0x1F19A), 0x1F201, 0x1F202, 0x1F21A, 0x1F22F, (0x1F232, 0x1F23A), 0x1F250, 0x1F251, 0x1F4F3, 0x1F4F4, 0x1F4F5, 0x1F4F6, 0x1F4DB, 0x24C2, 0x203C,
            0x2049, 0x2122, 0x2139, 0x1F6AB, 0x1F6AD, (0x1F6AE, 0x1F6B1), 0x1F6B3, 0x1F6B7, 0x1F6B8, (0x1F6B9, 0x1F6BC), 0x1F6BE, (0x1F6C2, 0x1F6C5), 0x1F6D0, 0x1F4B1, 0x1F4B2, 0x1F4B9, 0x1F3F3, 0x1F3F4, 0x1F6A9, 0x1F3C1,
            0x1F6AC, 0x1F6AF, 0x1F6B0, 0x1F6B2, 0x271D, 0x27A1, 0x2714)  # (the flags 🏁🚩🏳🏴 are moved to Flags below)
FLAGS_SINGLE = R(0x1F3C1, 0x1F6A9, 0x1F3F3, 0x1F3F4)

ORDER = [("flags_misc", FLAGS_SINGLE), ("smileys", SMILEYS), ("people", PEOPLE), ("animals", ANIMALS), ("food", FOOD), ("travel", TRAVEL), ("activities", ACTIVITIES), ("symbols", SYMBOLS)]

# extra search words: how people think of an emoji, which the official name does not say
ALIASES = {
    "😀": "happy smile", "😂": "lol laugh funny joy", "🤣": "lol rofl laugh", "😊": "happy smile blush", "😍": "love heart eyes", "🥰": "love adore", "😘": "kiss love", "😢": "sad cry", "😭": "sad cry sob",
    "😡": "angry mad", "😴": "sleep tired", "🤔": "think thinking hmm", "👍": "ok good yes like approve", "👎": "no bad dislike", "🙏": "pray please thanks thank you amen hands", "👏": "applause bravo clap",
    "🙌": "praise hooray", "💪": "strong muscle strength", "🧠": "brain mind think intelligence", "❤️": "love heart red", "🔥": "fire hot lit", "✨": "sparkles shine magic", "⭐": "star", "🌟": "star shine",
    "✅": "done check ok yes", "❌": "no wrong cross x", "⚠️": "warning caution", "💡": "idea light bulb", "🎉": "party celebrate tada congratulations", "🚀": "rocket launch fast", "💯": "hundred perfect score",
    "🕯️": "candle light prayer vigil", "📖": "book open read bible", "📚": "books library study", "✝️": "cross christian latin", "☦️": "orthodox cross", "⛪": "church", "🕊️": "dove peace spirit holy",
    "👼": "angel", "😇": "angel innocent halo", "💻": "laptop computer", "📱": "phone mobile", "☕": "coffee tea hot drink", "🍺": "beer", "🍷": "wine", "🍕": "pizza", "🐶": "dog puppy", "🐱": "cat kitten",
    "🌹": "rose love", "🌞": "sun", "🌙": "moon night", "🌈": "rainbow", "☀️": "sun sunny", "💰": "money bag rich", "🎵": "music note song", "🔒": "lock secure private", "🔑": "key", "📧": "email mail",
    "🏠": "home house", "🚗": "car", "✈️": "plane flight travel", "🐍": "snake python", "🤖": "robot bot ai", "👀": "eyes look watch", "🤝": "handshake deal agree", "💔": "broken heart sad",
}

def main(dump_path):
    """Build the emoji data file from a dump of the emoji list.

    Args:
        dump_path: the JSON written by dump_emoji.mjs ("cps": list of [code point, presentation]).

    Side effects:
        Names each emoji with Python's Unicode data (newer emoji that Python does not know are skipped), classifies it into a category and writes the data file for `ml emoji`.
    """
    dump = json.load(open(dump_path))
    rows = []
    seen = set()
    for cp, presentation in dump["cps"]:
        try:
            name = unicodedata.name(chr(cp)).lower()
        except ValueError:
            continue  # an emoji newer than Python's Unicode data: skipped
        category = "objects"
        for key, members in ORDER:
            if cp in members:
                category = "flags" if key == "flags_misc" else key
                break
        else:
            if 0x1F600 <= cp <= 0x1F64F:
                category = "smileys"
        char = chr(cp) + ("" if presentation else "️")
        if char in seen:
            continue
        seen.add(char)
        rows.append([char, name, category, ALIASES.get(char, "")])
    for flag, country in dump["flags"]:
        rows.append([flag, f"flag: {country.lower()}", "flags", "flag " + country.lower()])
    order = {c: i for i, c in enumerate(["smileys", "people", "animals", "food", "travel", "activities", "objects", "symbols", "flags"])}
    rows.sort(key=lambda r: order[r[2]])  # stable: inside a category the Unicode order stays
    json.dump(rows, sys.stdout, ensure_ascii=False, separators=(",", ":"))

if __name__ == "__main__":
    main(sys.argv[1])
