"""Uploaded data that the user approved: saved to disk so it survives a refresh, and every add/remove is logged."""
import os, json, re, datetime as dt, pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(HERE, "data", "uploads")
INDEX = os.path.join(DIR, "index.json")
LOG = os.path.join(DIR, "history.log")
os.makedirs(DIR, exist_ok=True)


def _now():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _log(action, name, detail=""):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{_now()}\t{action}\t{name}\t{detail}\n")


def list_datasets():
    if not os.path.exists(INDEX):
        return []
    return json.load(open(INDEX, encoding="utf-8"))


def _write(items):
    json.dump(items, open(INDEX, "w", encoding="utf-8"), indent=1, default=str)


def add(name, kind, df, rows=None, summary=None, links=None):
    items = [d for d in list_datasets() if d["name"] != name]
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", name)[:60] + "_" + dt.datetime.now().strftime("%H%M%S")
    path = os.path.join(DIR, slug + ".parquet")
    df.astype({c: "string" for c in df.columns if df[c].dtype == object}).to_parquet(path, index=False)
    item = {"name": name, "kind": kind, "rows": int(rows if rows is not None else len(df)), "added_at": _now(), "file": path,
            "summary": summary, "links": links, "columns": list(df.columns)}
    items.append(item)
    _write(items)
    _log("ADDED", name, f"{kind}, {item['rows']} rows")
    return item


def remove(name):
    items = list_datasets()
    keep = [d for d in items if d["name"] != name]
    for d in items:
        if d["name"] == name and os.path.exists(d["file"]):
            os.remove(d["file"])
    _write(keep)
    _log("REMOVED", name)


def load(item):
    return pd.read_parquet(item["file"])


def history():
    if not os.path.exists(LOG):
        return pd.DataFrame(columns=["When", "Action", "File", "Details"])
    return pd.read_csv(LOG, sep="\t", names=["When", "Action", "File", "Details"]).iloc[::-1]
