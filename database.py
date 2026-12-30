import sqlite3
from pathlib import Path

DB_FILE = Path(__file__).with_name("tasks.db")


def run(query, values=()):
    connection = sqlite3.connect(DB_FILE)
    with connection:
        rows = connection.execute(query, values).fetchall()
    connection.close()
    return rows


def create_table():
    run("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0
        )
    """)
    run("CREATE TABLE IF NOT EXISTS rules (template TEXT PRIMARY KEY, action TEXT NOT NULL)")

    columns = [row[1] for row in run("PRAGMA table_info(tasks)")]
    if "due" not in columns:
        run("ALTER TABLE tasks ADD COLUMN due TEXT")


def add_task(title, due=None):
    run("INSERT INTO tasks (title, due) VALUES (?, ?)", (title, due))


def get_tasks():
    return run("SELECT id, title, done, due FROM tasks ORDER BY due IS NULL, due, id")


def complete_task(task_id):
    run("UPDATE tasks SET done = 1 WHERE id = ?", (task_id,))


def set_done(task_id, done):
    run("UPDATE tasks SET done = ? WHERE id = ?", (int(done), task_id))


def delete_task(task_id):
    run("DELETE FROM tasks WHERE id = ?", (task_id,))


def save_rule(template, action):
    run("INSERT OR REPLACE INTO rules VALUES (?, ?)", (template, action))


def get_rules():
    return run("SELECT template, action FROM rules ORDER BY length(template) DESC")