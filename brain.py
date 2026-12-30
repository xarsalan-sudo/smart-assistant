import json
from datetime import datetime

from dotenv import load_dotenv
from google import genai

import database
from paths import DATA_DIR

load_dotenv(DATA_DIR / ".env")
MODEL = "gemini-3.5-flash-lite"

SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string",
                   "enum": ["add", "complete", "delete", "delete_all", "unknown"]},
        "task_id": {"type": "integer"},
        "title": {"type": "string"},
        "due": {"type": "string"},
        "reply": {"type": "string"},
    },
    "required": ["action", "task_id", "title", "due", "reply"],
}


def think(text):
    tasks = [{"id": t[0], "title": t[1], "done": bool(t[2])} for t in database.get_tasks()]
    prompt = f"""You control a to-do app. The user may write in any language or script.
Now: {datetime.now():%Y-%m-%d %H:%M, %A}
Tasks: {json.dumps(tasks, ensure_ascii=False)}
Phrases the user taught, as (template, action): {database.get_rules()}

A sentence that only names something to do, like "buy milk", means add.
For add: title in the user's words without command or time words. due is
"YYYY-MM-DD HH:MM", "YYYY-MM-DD" or "".
For complete or delete: task_id of the matching task, even across languages.
Use delete_all only when the user clearly asks to delete every task. If they ask
to delete only some group, such as all completed tasks, use "unknown".
If the command, task or time (am or pm) is unclear, use "unknown"
and put a short English question in reply."""

    client = genai.Client()
    response = client.models.generate_content(
        model=MODEL,
        contents=text,
        config={
            "system_instruction": prompt,
            "response_mime_type": "application/json",
            "response_json_schema": SCHEMA,
        },
    )
    return json.loads(response.text)
