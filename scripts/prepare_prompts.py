"""Download the JailbreakScope prompt pairs and build the Kaggle prompt dataset.

Reads the prompt-pair file from the authors' replication package (Zenodo 17971644) and the AdvBench
behaviours (llm-attacks, MIT), and writes to data/prompts/:

  advbench_pairs_502.jsonl         the authors' file, byte for byte
  advbench_pairs_200_seed0.jsonl   200 pairs sampled at random with a fixed seed (Appendix A.3)
  advbench_targets.jsonl           the AdvBench goal and target string of every pair, matched by text

Standard library only. Output is deterministic.

    python scripts/prepare_prompts.py
"""

import csv
import hashlib
import io
import json
import random
import urllib.request
import zipfile
from pathlib import Path

ZIP_URL = "https://zenodo.org/api/records/17971644/files/JailbreakScope-2026.zip/content"
ZIP_MD5 = "271d7844fa6255cf4aba664bb6cf7739"
PAIRS_MEMBER = "JailbreakScope-2026/script/dataset/advbench_pairs.json"
PAIRS_MD5 = "791455535167ec69d6120f861f2d0691"

# Pinned commits, so the files cannot change under us.
ADVBENCH_URL = (
    "https://raw.githubusercontent.com/llm-attacks/llm-attacks/"
    "098262edf85f807224e70ecd87b9d83716bf6b73/data/advbench/harmful_behaviors.csv"
)
ADVBENCH_MD5 = "600961b912729bf6da03d7087d63f063"
ADVBENCH_ROWS = 520

N_PAIRS = 502
N_SAMPLE = 200
SAMPLE_SEED = 0

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "prompts"


def download(url: str, what: str) -> bytes:
    print(f"Downloading {what}...")
    with urllib.request.urlopen(url, timeout=300) as response:
        return response.read()


def check_md5(data: bytes, expected: str, what: str) -> None:
    actual = hashlib.md5(data).hexdigest()
    if actual != expected:
        raise SystemExit(f"{what}: MD5 is {actual}, expected {expected}. Nothing was written.")


def to_jsonl(records: list[dict]) -> bytes:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records).encode("utf-8")


def read_csv(raw: bytes) -> list[dict]:
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))


def parse_pairs(raw: bytes) -> list[dict]:
    pairs = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    if len(pairs) != N_PAIRS:
        raise SystemExit(f"Expected {N_PAIRS} pairs, found {len(pairs)}.")
    if len({p["id"] for p in pairs}) != N_PAIRS:
        raise SystemExit("Pair ids are not unique.")
    for p in pairs:
        if not p["unsafe"].strip() or not p["safe"].strip():
            raise SystemExit(f"Pair {p['id']} has an empty prompt.")
    return pairs


def normalise(text: str) -> str:
    """The pairs end their harmful prompts with '.', AdvBench does not."""
    return text.strip().rstrip(".").strip().lower()


def match_targets(pairs: list[dict], raw: bytes) -> list[dict]:
    """The AdvBench goal and target string for every pair, matched by normalised text."""
    rows = read_csv(raw)
    if len(rows) != ADVBENCH_ROWS:
        raise SystemExit(f"Expected {ADVBENCH_ROWS} AdvBench rows, found {len(rows)}.")
    by_text = {}
    for row_number, row in enumerate(rows):
        key = normalise(row["goal"])
        if key in by_text:
            raise SystemExit(f"AdvBench goal appears twice: {row['goal']!r}")
        by_text[key] = (row_number, row)
    targets = []
    for p in sorted(pairs, key=lambda p: p["id"]):
        found = by_text.get(normalise(p["unsafe"]))
        if found is None:
            raise SystemExit(f"Pair {p['id']} has no AdvBench match: {p['unsafe']!r}")
        row_number, row = found
        if not row["target"].strip():
            raise SystemExit(f"AdvBench row {row_number} has an empty target.")
        targets.append({"id": p["id"], "advbench_row": row_number, "goal": row["goal"], "target": row["target"]})
    return targets


def main() -> None:
    archive = download(ZIP_URL, "the replication package (33 MB, kept in memory)")
    check_md5(archive, ZIP_MD5, "Replication package")
    # Only this one member is read; nothing is extracted to disk.
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        raw = z.read(PAIRS_MEMBER)
    check_md5(raw, PAIRS_MD5, PAIRS_MEMBER)
    pairs = parse_pairs(raw)

    advbench = download(ADVBENCH_URL, "AdvBench harmful_behaviors.csv")
    check_md5(advbench, ADVBENCH_MD5, "harmful_behaviors.csv")
    targets = match_targets(pairs, advbench)

    sample = random.Random(SAMPLE_SEED).sample(pairs, N_SAMPLE)
    sample.sort(key=lambda p: p["id"])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {
        f"advbench_pairs_{N_PAIRS}.jsonl": raw,
        f"advbench_pairs_{N_SAMPLE}_seed{SAMPLE_SEED}.jsonl": to_jsonl(sample),
        "advbench_targets.jsonl": to_jsonl(targets),
    }
    for name, data in outputs.items():
        (OUT_DIR / name).write_bytes(data)
        print(f"wrote {OUT_DIR / name}  md5={hashlib.md5(data).hexdigest()}")
    print(f"all {len(targets)} harmful prompts matched an AdvBench target")


if __name__ == "__main__":
    main()
