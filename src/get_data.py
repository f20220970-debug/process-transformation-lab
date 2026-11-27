"""Fetch the event log into data/.   python src/get_data.py   (~4 MB)

A real-life event log publicly released for process-mining research: the
receipt phase of an environmental permit application process.  Redistributed
in the pm4py test corpus.  Resources appear as pseudonyms; no personal
identifiers.
"""
import urllib.request
from pathlib import Path

URL = ("https://raw.githubusercontent.com/pm4py/pm4py-core/"
       "release/tests/input_data/receipt.xes")
OUT = Path(__file__).resolve().parents[1] / "data" / "receipt.xes"

if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        print(f"already present: {OUT}")
    else:
        print("downloading ~4 MB")
        urllib.request.urlretrieve(URL, OUT)
        print("saved", OUT)
