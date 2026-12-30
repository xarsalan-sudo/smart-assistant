import re
from pathlib import Path

import webview

import database
from ai import understand, find_matches
from brain import think
from dates import extract_due

PAGE = Path(__file__).parent / "ui" / "index.html"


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

    def command(self, text):
        try:
            result = think(text.strip())
        except Exception as error:
            print(error)
            return self.local_command(text)

        action = result["action"]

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
            result = understand(text.strip())
        except Exception as error:
            print(error)
            return {"message": "AI is not available. Check your internet or Ollama.", "keep": True}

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