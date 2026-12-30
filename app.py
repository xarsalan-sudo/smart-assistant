import re
from pathlib import Path

import webview

import database
from ai import understand, find_matches
from brain import think
from dates import extract_due

PAGE = Path(__file__).parent / "ui" / "index.html"

# Works without internet too
DELETE_ALL = r"(?:(?:delete|remove|clear) all(?: tasks)?|(?:sare|saare|sab)(?: tasks?)? (?:delete karo|delete kar do|hata do))"


class Api:
    def get_tasks(self):
        return database.get_tasks()

    def add_task(self, text):
        title, due, ask = extract_due(text.strip())
        if ask:
            return {"message": "Write am or pm, or subah or shaam before the time.", "keep": True}
        if not title:
            return {"message": "Enter a task name.", "keep": True}

        database.add_task(title, due)
        return {"message": f"Added: {title}"}

    def set_done(self, task_id, done):
        database.set_done(task_id, done)

    def delete_task(self, task_id):
        database.delete_task(task_id)

    def delete_all(self):
        database.delete_all()

    def ask_delete_all(self):
        count = len(database.get_tasks())
        if not count:
            return {"message": "There are no tasks to delete."}
        return {"message": "", "confirm_all": count}

    def command(self, text):
        text = text.strip()
        if re.fullmatch(DELETE_ALL, text.rstrip(".!"), re.IGNORECASE):
            return self.ask_delete_all()

        try:
            result = think(text)
        except Exception as error:
            print(error)
            return self.local_command(text)

        action = result["action"]

        if action == "delete_all":
            return self.ask_delete_all()

        if action == "add" and result["title"].strip():
            title = result["title"].strip()
            database.add_task(title, result["due"] or None)
            return {"message": f"Added: {title}"}

        titles = {t[0]: t[1] for t in database.get_tasks()}
        task_id = result["task_id"]

        if action == "complete" and task_id in titles:
            database.set_done(task_id, True)
            return {"message": f"Completed: {titles[task_id]}"}

        if action == "delete" and task_id in titles:
            return {"message": "", "confirm_id": task_id, "title": titles[task_id]}

        return {"message": result["reply"] or "I did not understand that.", "keep": True}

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
