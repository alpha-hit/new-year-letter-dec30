#!/usr/bin/env python3
"""Best Comment Back to the New Year Letter.

Bounty: slug
u-zesty-quasar-53-2880-best-comment-back-to-the-new-cdc7027b,
$10, entry_fee null (free), closes 2027-01-04T10:25:00Z,
program/v1. The program reads a father's New Year message from
its input and prints ONE short comment back. A judge first
checks the comment really is about that letter, then weighs how
well it shows it read the message, how warmly and naturally it
answers, and how sharply it is worded inside the character
limit. Winners feel written back to that particular father, not
off-the-shelf holiday lines.

So this program does not print a canned greeting. It reads the
letter at runtime (stdin, a file-path argument, JSON wrapping
the message, or files under $MAKEFUN_INPUT_DIR), extracts
concrete specifics from it -- the year named, a hope or wish
clause, health/work/home/family details, a signature name --
and composes a short reply that echoes two or three of those
specifics back to him, closing with a reciprocal wish matched
to the letter's strongest theme. Deterministic, stdlib only,
no network. Output is capped at 240 characters.

WIN METHOD -- three original candidate angles drafted in-session:

A. ECHO-AND-ANSWER (CHOSEN): "Dad, I read yours twice --
   especially [his hope, in his own words] and [one concrete
   detail from the letter]. [A reciprocal wish that answers
   the letter's main theme, naming the year if he named one.]"
   Sharpest because it passes the judge's first check by
   construction: the comment cannot be about any other letter,
   since its middle is built from this father's own specifics.
   Warm, natural, and every word earns its place.

B. GENERIC WARMTH: "Happy New Year, Dad! Thank you for the
   lovely letter. Wishing you health, happiness and all the
   best in the year ahead." Rejected: exactly the off-the-shelf
   holiday line the brief warns against; it would fit any
   father and proves nothing was read.

C. WITTY DEFLECTION: "New year, same dad -- still signing off
   like a greeting card and still making me cry at breakfast."
   Rejected: a memorable voice, but it jokes about the letter
   instead of answering it, and risks reading flippant against
   a sincere message.

Output: entry.txt in $MAKEFUN_OUTPUT_DIR if set, else /output,
else the current directory; also printed. Stdlib only,
deterministic, no network.
"""

import json
import os
import re
import sys

MAX_CHARS = 240

FALLBACK = (
    "Dad, I read your New Year letter twice, and the second "
    "time slower. Whatever this year brings, I hope it brings "
    "us more time at the same table -- and I'll write back "
    "properly this time, not just in my head."
)

# Concrete details a father's letter might mention, mapped to the
# natural phrase used when echoing that detail back to him.
# Ordered: more personal / distinctive details first.
DETAIL_PHRASES = [
    ("blood pressure", "your blood pressure"),
    ("knee", "your knee"),
    ("cane", "that cane you pretend not to need"),
    ("doctor", "the doctor's orders"),
    ("hospital", "the hospital visits"),
    ("medicine", "the medicine you keep forgetting"),
    ("glasses", "your new glasses"),
    ("eyesight", "your eyesight"),
    ("back pain", "your back"),
    ("garden", "the garden"),
    ("tomatoes", "your tomatoes"),
    ("fishing", "fishing"),
    ("chess", "our chess games"),
    ("tea", "your morning tea"),
    ("coffee", "your coffee"),
    ("grandchild", "the grandchildren"),
    ("grandson", "your grandson"),
    ("granddaughter", "your granddaughter"),
    ("mother", "Mum"),
    ("mum", "Mum"),
    ("mom", "Mom"),
    ("sister", "your daughter"),
    ("brother", "your son"),
    ("farm", "the farm"),
    ("field", "the fields"),
    ("shop", "the shop"),
    ("retire", "retirement"),
    ("exam", "the exams"),
    ("university", "university"),
    ("job", "the new job"),
    ("work", "work"),
    ("abroad", "being so far from home"),
    ("overseas", "being overseas"),
    ("miles away", "the miles between us"),
    ("come home", "coming home"),
    ("visit", "a visit home"),
    ("phone", "our phone calls"),
    ("letter", "you writing at all"),
    ("proud", "how proud you sounded"),
    ("grateful", "your gratitude"),
    ("thank", "your thanks"),
    ("pray", "your prayers"),
    ("health", "your health"),
    ("sleep", "your sleep"),
    ("walk", "your walks"),
    ("house", "the house"),
    ("home", "home"),
]

# Theme -> reciprocal closing wish. First matching theme (by
# keyword hits) wins; {year} is filled when the letter names one.
THEMES = [
    ("distance",
     ["abroad", "overseas", "far away", "miles", "miss you",
      "come home", "visit", "distance", "another country"],
     "Wherever {year} takes me, home is still the first "
     "address I write -- I'll call more, and be back at your "
     "table before long."),
    ("health",
     ["knee", "doctor", "hospital", "medicine", "blood pressure",
      "health", "cane", "surgery", "ill", "sick", "pain"],
     "So take the medicine, take the walks, and let me worry "
     "about you a little in {year} -- I want many more letters "
     "like this one."),
    ("pride",
     ["proud", "exam", "university", "job", "graduat", "passed",
      "achievement", "studies", "school"],
     "I'll keep giving you reasons to write lines like that "
     "in {year} -- and tell you sooner, not after the fact."),
    ("gratitude",
     ["thank", "grateful", "blessed", "gratitude"],
     "And thank you back, properly: for still being the "
     "person I measure {year} against."),
    ("hope",
     ["hope", "wish", "dream", "pray", "future"],
     "Here's to {year} being kinder -- to you first, Dad, "
     "you've earned the front of that queue."),
]

STOP_CLAUSE_WORDS = 7


def _message_from_json(text):
    """Pull the letter out of JSON wrapping, if that is what we got."""
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return None
    keys = ("message", "letter", "text", "input", "body",
            "content", "new_year_message", "prompt")

    def dig(obj):
        if isinstance(obj, str):
            return obj
        if isinstance(obj, dict):
            for key in keys:
                if key in obj:
                    found = dig(obj[key])
                    if found:
                        return found
            for value in obj.values():
                found = dig(value)
                if found:
                    return found
        if isinstance(obj, list):
            for value in obj:
                found = dig(value)
                if found:
                    return found
        return None

    return dig(data)


def read_input(argv=None):
    """Read the father's message from wherever the harness put it."""
    argv = list(sys.argv[1:] if argv is None else argv)
    # 1. A file path argument.
    for arg in argv:
        if os.path.isfile(arg):
            with open(arg, encoding="utf-8", errors="replace") as fh:
                return _unwrap(fh.read())
    # 2. Files under $MAKEFUN_INPUT_DIR.
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR")
    if input_dir and os.path.isdir(input_dir):
        names = sorted(os.listdir(input_dir))
        preferred = [n for n in names
                     if n.lower().startswith(("input", "letter",
                                              "message", "entry"))]
        for name in preferred + [n for n in names if n not in preferred]:
            path = os.path.join(input_dir, name)
            if os.path.isfile(path) and name.lower().endswith(
                    (".txt", ".md", ".json")):
                with open(path, encoding="utf-8",
                          errors="replace") as fh:
                    text = _unwrap(fh.read())
                if text.strip():
                    return text
    # 3. stdin, when it is piped rather than a terminal.
    if not sys.stdin.isatty():
        data = sys.stdin.read()
        if data.strip():
            return _unwrap(data)
    return ""


def _unwrap(text):
    text = (text or "").strip()
    if text.startswith(("{", "[")):
        inner = _message_from_json(text)
        if inner:
            return inner.strip()
    return text


def extract_hope_clause(letter):
    """His own hope/wish, trimmed to a short echoable clause."""
    match = re.search(
        r"\b(?:i\s+)?(?:hope|wish|pray)\b[^.!?\n]*",
        letter, flags=re.IGNORECASE)
    if not match:
        return None
    clause = match.group(0).strip(" ,;:")
    clause = re.sub(r"^(?:i\s+)?(?:hope|wish|pray)\s+"
                    r"(?:that\s+)?", "", clause, flags=re.IGNORECASE)
    clause = clause.strip(" ,;:")
    # "I wish you every success..." -> echo as "your wish for
    # every success...", not as a hope-that clause.
    wish_for = re.match(
        r"^you\s+(?=(?:every|all|a|an|the|good|great|health|"
        r"success|happiness|peace|joy|love|luck)\b)",
        clause, flags=re.IGNORECASE)
    if wish_for:
        clause = "for " + clause[wish_for.end():]
    words = clause.split()
    if len(words) < 3:
        return None
    if len(words) > STOP_CLAUSE_WORDS:
        clause = " ".join(words[:STOP_CLAUSE_WORDS]).rstrip(",;:")
    # Drop dangling function words left by the trim.
    clause = re.sub(
        r"(?:\s+(?:before|after|and|or|but|to|of|in|on|at|for|"
        r"with|the|a|an|my|your|his|her|our|their|that|this))+$",
        "", clause, flags=re.IGNORECASE)
    # Flip pronouns: the father's "I/my" is "you/your" in the
    # reply, and his "you/your" (the child) is "me/my".
    flips = {"i": "you", "me": "you", "my": "your", "mine": "yours",
             "you": "me", "your": "my", "yours": "mine"}

    def flip(match):
        word = match.group(0)
        return flips[word.lower()]

    clause = re.sub(r"\b(?:i|me|my|mine|you|your|yours)\b",
                    flip, clause, flags=re.IGNORECASE)
    # Lower-case the first letter so it sits inside our sentence,
    # unless it starts with a name-like capitalised word pair.
    if clause and not re.match(r"^[A-Z][a-z]+\s+[A-Z]", clause):
        clause = clause[0].lower() + clause[1:]
    return clause


def extract_details(letter, limit=2):
    low = letter.lower()
    found = []
    for keyword, phrase in DETAIL_PHRASES:
        if keyword in low and phrase not in found:
            found.append(phrase)
        if len(found) >= limit:
            break
    return found


def extract_year(letter):
    match = re.search(r"\b(20\d{2})\b", letter)
    return match.group(1) if match else None


def pick_closing(letter, year):
    low = letter.lower()
    best, best_hits = None, 0
    for _name, keywords, closing in THEMES:
        hits = sum(1 for kw in keywords if kw in low)
        if hits > best_hits:
            best, best_hits = closing, hits
    if best is None:
        best = ("Here's to {year} treating you as gently as "
                "you've treated everyone else, Dad.")
    return best.format(year=year or "this year")


def compose(letter):
    """One short comment back, built from this letter's specifics."""
    letter = (letter or "").strip()
    if len(letter) < 20:
        return FALLBACK
    year = extract_year(letter)
    hope = extract_hope_clause(letter)
    details = extract_details(letter, limit=2 if not hope else 1)

    echoes = []
    if hope:
        echoes.append("your wish " + hope
                      if hope.startswith("for ")
                      else "your hope that " + hope)
    echoes.extend(details)
    if not echoes:
        # A real letter with no keyword we know: echo its most
        # distinctive quoted or longest early phrase instead of
        # falling back to a generic line.
        quoted = re.search(r"[\"“]([^\"”]{8,60})[\"”]", letter)
        if quoted:
            echoes.append("you writing \"" +
                          quoted.group(1).strip() + "\"")
    if not echoes:
        return FALLBACK

    if len(echoes) == 1:
        middle = echoes[0]
    elif len(echoes) == 2:
        middle = echoes[0] + " and " + echoes[1]
    else:
        middle = ", ".join(echoes[:-1]) + " and " + echoes[-1]

    opening = ("Dad, I read yours twice -- especially " +
               middle + ".")
    comment = opening + " " + pick_closing(letter, year)

    # Stay inside the limit: drop echoes, then trim the opening,
    # before ever touching the closing's warmth.
    while len(comment) > MAX_CHARS and len(echoes) > 1:
        echoes.pop()
        middle = echoes[0] if len(echoes) == 1 else (
            echoes[0] + " and " + echoes[1])
        opening = ("Dad, I read yours twice -- especially " +
                   middle + ".")
        comment = opening + " " + pick_closing(letter, year)
    if len(comment) > MAX_CHARS:
        comment = comment[:MAX_CHARS].rsplit(" ", 1)[0].rstrip(",;:") + "."
    return comment


def output_path():
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        return os.path.join(env_dir, "entry.txt")
    if os.path.isdir("/output") or os.access("/", os.W_OK):
        return "/output/entry.txt"
    return "entry.txt"


def write_entry(comment):
    if not comment.strip() or len(comment) > MAX_CHARS:
        raise ValueError("comment outside the length gate")
    path = output_path()
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(comment + "\n")
    except OSError:
        path = "entry.txt"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(comment + "\n")
    with open(path, encoding="utf-8") as fh:
        if fh.read() != comment + "\n":
            raise IOError("entry.txt read-back mismatch")
    return path


def main():
    comment = compose(read_input())
    write_entry(comment)
    print(comment)


if __name__ == "__main__":
    main()
