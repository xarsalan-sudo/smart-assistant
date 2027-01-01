import json
from datetime import datetime
from urllib.request import Request, urlopen

import database

# Your Worker address. It is public; the API key stays on the server.
SERVER_URL = "https://smart-assistant-api.arsalanashraf.workers.dev"


def think(text, language="English"):
    tasks = sorted(database.get_tasks(), key=lambda t: t[2])[:100]
    body = {
        "text": text,
        "language": language,
        "now": f"{datetime.now():%Y-%m-%d %H:%M, %A}",
        "tasks": [{"id": t[0], "title": t[1][:100], "done": bool(t[2]), "due": t[3]} for t in tasks],
        "rules": database.get_rules()[:30],
    }
    request = Request(
        SERVER_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "SmartAssistant/1.1"},
    )
    with urlopen(request, timeout=20) as response:
        return json.load(response)