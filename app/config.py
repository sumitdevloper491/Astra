import json
import pathlib

PATH = pathlib.Path(__file__).parent.parent / "config.json"


def load():
    if not PATH.exists():
        return {}
    try:
        return json.loads(PATH.read_text())
    except Exception:
        return {}


def get(key, default=None):
    return load().get(key) or default
