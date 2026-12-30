import json
import re

from ollama import chat

import database

MODEL = "gemma3:4b"

SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": ["add", "complete", "delete", "unknown"]},
        "task": {"type": "string"},
    },
    "required": ["action", "task"],
}

PROMPT = """You read commands for a to-do app. The user writes in English or Hinglish.
Return the action and the task name.
The task name must not contain command words like add, karo, delete, hata do, ho gaya.
If the command is unclear, use the action "unknown" and an empty task.

Examples:
"add buy milk" -> {"action": "add", "task": "buy milk"}
"milk add karo" -> {"action": "add", "task": "milk"}
"gym wala task hata do" -> {"action": "delete", "task": "gym"}
"python padh liya" -> {"action": "complete", "task": "python"}
"abc" -> {"action": "unknown", "task": ""}"""

RULES = [
    ("add", r"(.+?) add (?:karo|kar do)"),
    ("delete", r"(.+?)(?: wala task)? (?:delete karo|remove karo|hata do)"),
    ("complete", r"(.+?)(?: wala task)? (?:ho gaya|complete karo)"),
    ("add", r"add (.+)"),
    ("delete", r"(?:delete|remove) (.+)"),
    ("complete", r"(?:complete|done) (.+)"),
]

ALIASES = [
    ("milk", "doodh", "dhood", "dudh"),
    ("water", "paani", "pani"),
    ("book", "kitab", "kitaab"),
    ("medicine", "dawai", "dawa"),
    ("vegetables", "sabzi", "sabji"),
]


def match_learned(text):
    for template, action in database.get_rules():
        before, after = template.split("{task}")
        pattern = re.escape(before) + "(.+)" + re.escape(after)
        found = re.fullmatch(pattern, text.strip(), re.IGNORECASE)
        if found:
            return {"action": action, "task": found.group(1).strip()}
    return None


def match_rules(text):
    for action, pattern in RULES:
        found = re.fullmatch(pattern, text.strip(), re.IGNORECASE)
        if found:
            name = found.group(1).strip()
            if name.lower() not in ("karo", "kar do"):
                return {"action": action, "task": name}
    return None


def understand(text):
    result = match_learned(text) or match_rules(text)
    if result:
        return result

    response = chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": text},
        ],
        format=SCHEMA,
        options={"temperature": 0},
        keep_alive="30m",
    )
    return json.loads(response.message.content)


def normalize(text):
    lookup = {word: group[0] for group in ALIASES for word in group}
    return " ".join(lookup.get(word, word) for word in text.lower().split())


def ai_match(name, tasks):
    if not tasks:
        return []

    titles = "\n".join(f"{i}. {task[1]}" for i, task in enumerate(tasks, start=1))
    response = chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": "Pick the task that means the same as the user's words, "
                                          "in English, Hindi or Hinglish. Answer 0 if none matches."},
            {"role": "user", "content": f"Tasks:\n{titles}\n\nWords: {name}"},
        ],
        format={"type": "object", "properties": {"number": {"type": "integer"}}, "required": ["number"]},
        options={"temperature": 0},
        keep_alive="30m",
    )
    number = json.loads(response.message.content)["number"]
    return [tasks[number - 1]] if 1 <= number <= len(tasks) else []


def find_matches(name, tasks):
    key = normalize(name)
    exact = [t for t in tasks if normalize(t[1]) == key]
    if exact:
        return exact[:1]

    partial = [t for t in tasks if key in normalize(t[1])]
    if partial:
        return partial

    try:
        return ai_match(name, tasks)
    except Exception as error:
        print(error)
        return []


if __name__ == "__main__":
    database.create_table()
    while True:
        text = input("> ")
        if text == "exit":
            break
        print(understand(text))