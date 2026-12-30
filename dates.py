import re
from datetime import datetime, timedelta
from difflib import get_close_matches

DAYS = {"aaj": 0, "today": 0, "kal": 1, "tomorrow": 1, "parso": 2}
WORDS = list(DAYS) + ["subah", "dopahar", "shaam", "raat", "baje"]
SHORT = {"kl": "kal", "aj": "aaj"}

TIME = r"\b(?:at\s+)?(?:(subah|dopahar|shaam|raat)\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm|baje)\b(?:\s+ko\b)?"


def fix_word(match):
    word = match.group()
    lower = word.lower()
    if lower in SHORT:
        return SHORT[lower]
    if len(lower) < 3:
        return word
    close = get_close_matches(lower, WORDS, n=1, cutoff=0.8)
    return close[0] if close else word


def fix_spelling(text):
    if not re.search(r"\d", text):
        return text
    text = re.sub(r"[A-Za-z]+", fix_word, text)
    # "5 baje shaam" -> "shaam 5 baje"
    return re.sub(r"(\d{1,2}(?::\d{2})?)\s*baje\s+(subah|dopahar|shaam|raat)\b",
                  r"\2 \1 baje", text, flags=re.IGNORECASE)


def extract_due(original):
    text = fix_spelling(original)
    day = None

    for word, offset in DAYS.items():
        pattern = rf"\b{word}\b"
        if re.search(pattern, text, re.IGNORECASE):
            day = datetime.now().date() + timedelta(days=offset)
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)
            break

    clock = None
    found = re.search(TIME, text, re.IGNORECASE)

    if found:
        period, hour, minute, suffix = found.groups()
        period = (period or "").lower()
        suffix = suffix.lower()
        hour, minute = int(hour), int(minute or 0)

        if hour > 23 or minute > 59 or (suffix != "baje" and not 1 <= hour <= 12):
            return original, None, False

        if suffix == "baje" and not period and 1 <= hour <= 12:
            return original, None, True

        pm = suffix == "pm" or period in ("dopahar", "shaam") or (period == "raat" and 6 <= hour < 12)
        am = suffix == "am" or period == "subah" or (period == "raat" and not pm)

        if pm and hour < 12:
            hour += 12
        elif am and hour == 12:
            hour = 0

        clock = f"{hour:02d}:{minute:02d}"
        text = text[:found.start()] + text[found.end():]
        day = day or datetime.now().date()

    title = " ".join(text.split())
    due = None
    if day:
        due = f"{day} {clock}" if clock else str(day)

    return title, due, False


if __name__ == "__main__":
    while True:
        text = input("> ")
        if text == "exit":
            break
        print(extract_due(text))