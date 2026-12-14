import importlib.util
import pathlib

MODS = pathlib.Path(__file__).parent.parent / "modules"


def discover():
    found = {}
    for path in sorted(MODS.rglob("*.py")):
        if path.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(
            f"m_{path.stem}_{abs(hash(str(path)))}", path)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception:
            continue
        meta = getattr(mod, "META", None)
        fn = getattr(mod, "run", None)
        if meta and callable(fn):
            found[meta["name"]] = {
                "name": meta["name"],
                "category": meta.get("category", "misc"),
                "description": meta.get("description", ""),
                "fields": meta.get("fields", []),
                "run": fn,
            }
    return found
