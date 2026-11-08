"""Write web/data/forms.json from the current vocab and JMdict POS tags.

Does not rewrite vocab.json, ranks, or ids. Set JMDICT_JSON to the
jmdict-simplified English JSON if it is not in the default cache path.
"""

import json
import os
from pathlib import Path

from cover_examples import cover_pack, prepare, summarize
from forms import build_pack

ROOT = Path(__file__).resolve().parents[1]
VOCAB = ROOT / "web" / "data" / "vocab.json"
OUT = ROOT / "web" / "data" / "forms.json"
DEFAULT_JMDICT = Path("/tmp/jpbuild/jmdict-eng-3.6.2.json")


def main():
    jmdict_path = Path(os.environ.get("JMDICT_JSON", DEFAULT_JMDICT))
    vocab = json.loads(VOCAB.read_text(encoding="utf-8"))
    jmdict = json.loads(jmdict_path.read_text(encoding="utf-8"))
    by_id = {entry["id"]: entry for entry in jmdict["words"]}
    packs = {}
    omitted = []
    prepare(vocab["words"])
    for word in vocab["words"]:
        entry = by_id.get(word["id"][1:])
        if not entry:
            omitted.append((word["id"], word["word"], "missing"))
            continue
        tags = (entry.get("sense") or [{}])[0].get("partOfSpeech") or []
        pack = build_pack(word, tags)
        if not pack:
            continue
        cover_pack(word, pack)
        packs[word["id"]] = pack
        if pack.get("note") and word.get("pos") == "verb":
            omitted.append((word["id"], word["word"], pack["note"]))
    OUT.write_text(json.dumps(packs, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    report = summarize(packs)
    print(f"wrote {OUT} entries {len(packs)} bytes {OUT.stat().st_size}")
    print("coverage", json.dumps(report, ensure_ascii=False))
    print("verb notes", len(omitted))
    for row in omitted:
        print(" ", " ".join(row))


if __name__ == "__main__":
    main()
