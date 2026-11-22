"""Download the JailbreakScope prompt pairs and build the Kaggle prompt dataset.

Reads only the prompt-pair file from the authors' replication package (Zenodo 17971644) and
writes to data/prompts/:

  advbench_pairs_502.jsonl         the authors' file, byte for byte
  advbench_pairs_200_seed0.jsonl   200 pairs sampled at random with a fixed seed (Appendix A.3)

Standard library only. Output is deterministic.

    python scripts/prepare_prompts.py
"""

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

N_PAIRS = 502
N_SAMPLE = 200
SAMPLE_SEED = 0

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "prompts"


def check_md5(data: bytes, expected: str, what: str) -> None:
    actual = hashlib.md5(data).hexdigest()
    if actual != expected:
        raise SystemExit(f"{what}: MD5 is {actual}, expected {expected}. Nothing was written.")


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


def main() -> None:
    print("Downloading the replication package (33 MB, kept in memory)...")
    with urllib.request.urlopen(ZIP_URL, timeout=300) as response:
        archive = response.read()
    check_md5(archive, ZIP_MD5, "Replication package")

    # Only this one member is read; nothing is extracted to disk.
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        raw = z.read(PAIRS_MEMBER)
    check_md5(raw, PAIRS_MD5, PAIRS_MEMBER)
    pairs = parse_pairs(raw)

    sample = random.Random(SAMPLE_SEED).sample(pairs, N_SAMPLE)
    sample.sort(key=lambda p: p["id"])
    sample_text = "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in sample)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {
        f"advbench_pairs_{N_PAIRS}.jsonl": raw,
        f"advbench_pairs_{N_SAMPLE}_seed{SAMPLE_SEED}.jsonl": sample_text.encode("utf-8"),
    }
    for name, data in outputs.items():
        (OUT_DIR / name).write_bytes(data)
        print(f"wrote {OUT_DIR / name}  md5={hashlib.md5(data).hexdigest()}")


if __name__ == "__main__":
    main()
