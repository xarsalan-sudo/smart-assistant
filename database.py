import sqlite3

from paths import DATA_DIR

DB_FILE = DATA_DIR / "tasks.db"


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

    run("CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL)")

    run("CREATE TABLE IF NOT EXISTS memory (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "request TEXT NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL)")

    run("""
        CREATE TABLE IF NOT EXISTS memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL
        )
    """)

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


def update_task(task_id, title, due):
    run("UPDATE tasks SET title = ?, due = ? WHERE id = ?", (title, due, task_id))


def delete_all():
    run("DELETE FROM tasks")


def get_rules():
    return run("SELECT template, action FROM rules ORDER BY length(template) DESC")


def get_setting(name, default):
    rows = run("SELECT value FROM settings WHERE name = ?", (name,))
    return rows[0][0] if rows else default


def save_setting(name, value):
    run("INSERT OR REPLACE INTO settings (name, value) VALUES (?, ?)", (name, value))


def save_memory(request, question, answer):
    run("INSERT INTO memory (request, question, answer) VALUES (?, ?, ?)",
        (request, question, answer))


def get_memory():
    rows = run("SELECT request, question, answer FROM memory ORDER BY id DESC LIMIT 20")
    return [{"request": r, "question": q, "answer": a} for r, q, a in rows]


def save_memory(request, question, answer):
    run("INSERT INTO memory (request, question, answer) VALUES (?, ?, ?)",
        (request, question, answer))


def get_memory(limit=20):
    return run("SELECT request, question, answer FROM memory ORDER BY id DESC LIMIT ?", (limit,))