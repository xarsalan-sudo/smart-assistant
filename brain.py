import json
from datetime import datetime
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import database

# Your Worker address. It is public; the API key stays on the server.
SERVER_URL = "https://smart-assistant-api.arsalanashraf.workers.dev"


def think(text, language="English"):
    tasks = sorted(database.get_tasks(), key=lambda t: t[2])[:100]
    body = {
        "text": text,
        "language": language,
        "memory": [{"request": r[:150], "question": q[:150], "answer": a[:80]}
                   for r, q, a in database.get_memory(10)],
        "now": f"{datetime.now():%Y-%m-%d %H:%M, %A}",
        "tasks": [{"id": t[0], "title": t[1][:100], "done": bool(t[2]), "due": t[3]} for t in tasks],
        "rules": database.get_rules()[:30],
    }
    request = Request(
        SERVER_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "SmartAssistant/1.1"},
    )
    try:
        with urlopen(request, timeout=20) as response:
            return json.load(response)
    except HTTPError as error:
        # Show the server's own explanation in the terminal
        detail = error.read().decode("utf-8", "replace")
        print(f"Server error {error.code}: {detail}")
        raise