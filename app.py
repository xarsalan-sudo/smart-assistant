import re
from pathlib import Path

import webview

import database
from ai import understand

PAGE = Path(__file__).parent / "ui" / "index.html"


class Api:
    def get_tasks(self):
        return database.get_tasks()

    def add_task(self, title):
        if title.strip():
            database.add_task(title.strip())

    def set_done(self, task_id, done):
        database.set_done(task_id, done)

    def delete_task(self, task_id):
        database.delete_task(task_id)

    def command(self, text):
        try:
            result = understand(text.strip())
        except Exception as error:
            print(error)
            return {"message": "AI is not available. Check Ollama."}

        action = result["action"]
        name = result["task"].strip()

        if action == "unknown" or not name:
            return {"message": "I did not understand that."}

        if action == "add":
            database.add_task(name)
            return {"message": f"Added: {name}"}

        matches = [t for t in database.get_tasks() if name.lower() in t[1].lower()]
        exact = [t for t in matches if t[1].lower() == name.lower()]
        if exact:
            matches = exact[:1]

        if len(matches) != 1:
            return {"message": f"Found {len(matches)} matching tasks. Use the buttons or be specific."}

        task_id, title, done = matches[0]

        if action == "complete":
            database.set_done(task_id, True)
            return {"message": f"Completed: {title}"}

        return {"message": "", "confirm_id": task_id, "title": title}

    def teach(self, text, action, task):
        text, task = text.strip(), task.strip()
        found = re.search(re.escape(task), text, re.IGNORECASE)
        if action not in ("add", "complete", "delete") or not task or not found:
            return False

        template = text[:found.start()] + "{task}" + text[found.end():]
        if template == "{task}":
            return False

        database.save_rule(template, action)
        return True


database.create_table()
webview.create_window("Smart Assistant", str(PAGE), js_api=Api(), width=800, height=560)
webview.start()