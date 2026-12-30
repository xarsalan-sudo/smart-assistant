from pathlib import Path
import webview
import database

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


database.create_table()
webview.create_window("Smart Assistant", str(PAGE), js_api=Api(), width=800, height=560)
webview.start()