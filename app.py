import re
from datetime import datetime
from pathlib import Path

import webview

import database
from ai import understand, find_matches
from brain import think
from dates import extract_due

PAGE = Path(__file__).parent / "ui" / "index.html"

# Works without internet too
DELETE_ALL = r"(?:(?:delete|remove|clear) all(?: tasks)?|(?:sare|saare|sab)(?: tasks?)? (?:delete karo|delete kar do|hata do))"


LANGUAGES = ("English", "Urdu")  # more coming soon


def clean_due(due):
    """Accept only the two date formats the app understands."""
    due = due.strip().replace("T", " ")
    if len(due) == 19:  # drop seconds
        due = due[:16]
    for pattern in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(due, pattern).strftime(pattern)
        except ValueError:
            pass
    return None


PAST_MESSAGE = "That time has already passed. Please give a new time."


# An hour followed by "baje" (any script) could be morning or evening
BARE_HOUR = r"(?<![\d:])(1[0-2]|0?[1-9])(?::([0-5]\d))?\s*(?:baje|bje|o'clock|بجے|बजे)"
DAY_PART = (r"\d\s*[ap]\.?m\b|\b(?:subah|subha|subh|dopahar|dopehar|shaam|sham|raat|"
            r"morning|afternoon|evening|night|tonight|noon)\b|صبح|دوپہر|شام|رات|सुबह|दोपहर|शाम|रात")


# Commands that name neither a task nor an action
VAGUE = (r"(?:(?:isko|isse|isey|ise|usko|usse|use|is ko|us ko|ye|yeh)\s+)?(?:kar\s?do|kardo|kar den?|karo)"
         r"|do (?:it|this|that)(?: one)?|(?:اسے|اس کو|یہ)\s*(?:کر دو|کرو)")


def unclear_time(text):
    """Return two choices like ["6:00 AM", "6:00 PM"] when the user must choose."""
    found = re.search(BARE_HOUR, text, re.IGNORECASE)
    if not found or re.search(DAY_PART, text, re.IGNORECASE):
        return None
    time = f"{int(found.group(1))}:{found.group(2) or '00'}"
    return [f"{time} AM", f"{time} PM"]


def is_past(due):
    if not due:
        return False
    now = datetime.now()
    if len(due) == 10:  # date only
        return due < f"{now:%Y-%m-%d}"
    return due < f"{now:%Y-%m-%d %H:%M}"


class Api:
    def get_time_format(self):
        return database.get_setting("time_format", "12")

    def set_time_format(self, value):
        if value in ("12", "24"):
            database.save_setting("time_format", value)

    def get_language(self):
        return database.get_setting("language", "English")

    def set_language(self, language):
        if language in LANGUAGES:
            database.save_setting("language", language)

    def get_tasks(self):
        return database.get_tasks()

    def add_task(self, text):
        title, due, ask = extract_due(text.strip())
        if ask:
            return {"message": "Write am or pm, or subah or shaam before the time.", "keep": True}
        if not title:
            return {"message": "Enter a task name.", "keep": True}

        if is_past(due):
            return {"message": PAST_MESSAGE, "keep": True}

        if is_past(due):
            return {"message": "That time has already passed. Give a future time.", "keep": True}

        database.add_task(title, due)
        return {"message": f"Added: {title}"}

    def set_done(self, task_id, done):
        database.set_done(task_id, done)

    def delete_task(self, task_id):
        database.delete_task(task_id)

    def update_task(self, task_id, title, date, time):
        title = title.strip()
        if not title:
            return {"message": "Task name cannot be empty.", "keep": True}

        if time and not date:
            date = str(datetime.now().date())
        due = f"{date} {time}".strip() or None

        old_due = next((t[3] for t in database.get_tasks() if t[0] == task_id), None)
        if due != old_due and is_past(due):
            return {"message": PAST_MESSAGE, "keep": True}

        database.update_task(task_id, title, due)
        return {"message": f"Updated: {title}"}

    def delete_all(self):
        database.delete_all()

    def ask_delete_all(self):
        count = len(database.get_tasks())
        if not count:
            return {"message": "There are no tasks to delete."}
        return {"message": "", "confirm_all": count}

    def add_many(self, items):
        new = [(i["title"].strip(), clean_due(i["due"])) for i in items if i["title"].strip()]
        if not new:
            return {"message": "Enter a task name.", "keep": True}
        if any(is_past(due) for _, due in new):
            return {"message": "That time has already passed. Give a future time.", "keep": True}

        for title, due in new:
            database.add_task(title, due)
        return {"message": "Added: " + ", ".join(title for title, _ in new)}

    def update_many(self, changes, tasks):
        edits = []
        for change in changes:
            task = tasks.get(change["id"])
            if not task:
                continue
            task_id, old_title, old_done, old_due = task
            title = change["title"].strip() or old_title
            due = clean_due(change["due"]) or old_due  # never lose a date by mistake
            done = change["done"]

            if (title, due, done) == (old_title, old_due, bool(old_done)):
                continue  # nothing is different
            if due != old_due and is_past(due):
                return {"message": "That time has already passed. Give a future time.", "keep": True}
            edits.append((task_id, title, due, done))

        if not edits:
            return {"message": "Nothing was changed. Please say it another way.", "keep": True}

        for task_id, title, due, done in edits:
            database.update_task(task_id, title, due)
            database.set_done(task_id, done)

        if len(edits) == 1:
            return {"message": f"Updated: {edits[0][1]}"}
        return {"message": f"Updated {len(edits)} tasks."}

    def ask_which_task(self):
        titles = [t[1] for t in database.get_tasks() if not t[2]]
        if not titles:
            return {"message": "There are no open tasks."}
        return {"message": "", "keep": True, "question": "Which task?",
                "options": titles[:6], "original": "vague"}

    def vague_answer(self, original, answer):
        tasks = database.get_tasks()

        if original == "vague":  # the answer names a task
            found = [t for t in tasks if t[1].lower() == answer.lower()]
            found = found or [t for t in tasks if answer.lower() in t[1].lower()]
            if len(found) != 1:
                return {"message": "Please name one task exactly.", "keep": True}
            return {"message": "", "keep": True, "question": f"What should I do with “{found[0][1]}”?",
                    "options": ["Complete", "Delete"], "original": f"vague:{found[0][0]}"}

        task_id = int(original.split(":")[1])
        title = next((t[1] for t in tasks if t[0] == task_id), None)
        choice = answer.lower()
        if title and choice == "complete":
            database.set_done(task_id, True)
            return {"message": f"Completed: {title}"}
        if title and choice == "delete":
            return {"message": "", "confirm_id": task_id, "title": title}
        return {"message": "Choose Complete or Delete.", "keep": True}

    def command(self, text):
        text = text.strip()
        if re.fullmatch(DELETE_ALL, text.rstrip(".!"), re.IGNORECASE):
            return self.ask_delete_all()

        if re.fullmatch(VAGUE, text.rstrip(".!?۔ "), re.IGNORECASE):
            return self.ask_which_task()

        choices = unclear_time(text)
        if choices:
            return {"message": "", "keep": True, "question": "Morning or evening?",
                    "options": choices, "original": text}

        try:
            result = think(text, self.get_language())
        except Exception as error:
            print(error)
            return self.local_command(text)

        action = result["action"]
        tasks = {t[0]: t for t in database.get_tasks()}

        if action == "delete_all":
            return self.ask_delete_all()

        if action == "add":
            return self.add_many(result["items"])

        if action == "update":
            return self.update_many(result["changes"], tasks)

        if action == "delete":
            ids = [i for i in dict.fromkeys(result["ids"]) if i in tasks]
            if ids:
                return {"message": "", "confirm_ids": ids, "titles": [tasks[i][1] for i in ids]}

        if action == "unknown" and result["reply"]:
            return {"message": "", "keep": True, "question": result["reply"],
                    "options": result.get("options", [])[:3], "original": text}

        return {"message": result["reply"] or "No matching task found.", "keep": True}

    def answer(self, original, question, answer):
        answer = answer.strip()[:80]
        if not answer:
            return {"message": "No answer given.", "keep": True}

        if original.startswith("vague"):
            return self.vague_answer(original, answer)

        if question == "Morning or evening?":
            # Put the chosen time into the sentence, so it also works offline
            return self.command(re.sub(BARE_HOUR, answer, original, count=1, flags=re.IGNORECASE))

        database.save_memory(original.split("\n")[0], question, answer)
        return self.command(f"{original}\nQuestion: {question}\nMy answer: {answer}")

    def delete_tasks(self, ids):
        for task_id in ids:
            database.delete_task(task_id)

    def local_command(self, text):
        try:
            result = understand(text)
        except Exception as error:
            print(error)
            return {"message": "AI is not available. Check your internet.", "keep": True}

        action = result["action"]
        name = result["task"].strip()

        if action == "unknown" or not name:
            return {"message": "I did not understand that.", "keep": True}

        if action == "add":
            return self.add_task(name)

        tasks = sorted(database.get_tasks(), key=lambda t: t[2])
        matches = find_matches(name, tasks)

        if len(matches) != 1:
            return {"message": f"Found {len(matches)} matching tasks. Use the buttons or be specific."}

        task_id, title = matches[0][:2]

        if action == "complete":
            database.set_done(task_id, True)
            return {"message": f"Completed: {title}"}

        return {"message": "", "confirm_id": task_id, "title": title}


database.create_table()
webview.create_window("Smart Assistant", str(PAGE), js_api=Api(),
                      width=900, height=600, min_size=(480, 420))
webview.start()