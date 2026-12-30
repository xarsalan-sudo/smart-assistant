import re
from datetime import datetime, timedelta

DAYS = {"aaj": 0, "today": 0, "kal": 1, "tomorrow": 1, "parso": 2}

TIME = r"\b(?:at\s+)?(?:(subah|dopahar|shaam|raat)\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm|baje)\b(?:\s+ko\b)?"


def extract_due(original):
    text = original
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