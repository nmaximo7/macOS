// dump_emoji.mjs - run with Node (node tools/dump_emoji.mjs > dump.json). You do NOT need to run it: the result is already shipped.
// WHY JavaScript for a Python project? Node's regular expressions know Unicode PROPERTIES: /\p{Emoji}/u asks the Unicode database
// "is this character an emoji?", which Python's `re` cannot do. And Intl.DisplayNames knows the English name of every country.
// Output: {"cps": [[codepoint, drawn-as-emoji-by-default?], ...], "flags": [[flag, "Spain"], ...]} for tools/make_emoji_data.py.
const out = {cps: [], flags: []};
// every code point from U+0100 to U+1FFFF that is an emoji, except skin-tone modifiers, regional indicators (the halves of flags)
// and "components" (invisible glue): those only make sense combined.
for (let cp = 0x100; cp <= 0x1FFFF; cp++) {
  const ch = String.fromCodePoint(cp);
  if (/\p{Emoji}/u.test(ch) && !/\p{Emoji_Modifier}/u.test(ch) && !/\p{Regional_Indicator}/u.test(ch) && !/\p{Emoji_Component}/u.test(ch)) out.cps.push([cp, /\p{Emoji_Presentation}/u.test(ch)]);
}
// A flag emoji is TWO "regional indicator" letters: Spain = ES = U+1F1EA U+1F1F8. We try every pair AA..ZZ, keep the ones that are
// real countries (the name differs from the code) and real flags (\p{RGI_Emoji} = a recommended emoji sequence).
const names = new Intl.DisplayNames(["en"], {type: "region"});
for (let a = 65; a <= 90; a++) for (let b = 65; b <= 90; b++) {
  const code = String.fromCharCode(a, b);
  let name; try { name = names.of(code); } catch { continue; }
  if (!name || name === code) continue;
  const flag = String.fromCodePoint(0x1F1E6 + a - 65, 0x1F1E6 + b - 65);
  if (/^\p{RGI_Emoji}$/v.test(flag)) out.flags.push([flag, name]);
}
console.log(JSON.stringify(out));
