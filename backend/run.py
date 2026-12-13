"""Start on loopback only. Reopening the launcher reuses a running album."""
import json
from threading import Thread
from time import sleep
from urllib.request import urlopen
import webbrowser

import uvicorn


URL = "http://127.0.0.1:8765/"


def ready():
    try:
        with urlopen(URL + "openapi.json", timeout=1) as response:
            return "/api/memories" in json.load(response)["paths"]
    except (OSError, ValueError, KeyError):
        return False


def launch():
    for _ in range(50):
        if ready():
            webbrowser.open(URL)
            break
        sleep(0.15)


if __name__ == "__main__":
    if ready():
        webbrowser.open(URL)
    else:
        Thread(target=launch, daemon=True).start()
        uvicorn.run("backend.main:app", host="127.0.0.1", port=8765)
