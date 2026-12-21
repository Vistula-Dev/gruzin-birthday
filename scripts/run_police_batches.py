"""Run police archives in resumable batches. Raw results require editorial review."""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SEEDS = ROOT / "scripts" / "police_archives_repaired.txt"
OUTPUT = ROOT / ".scraper-police-run"
BATCH_SIZE = 12


def main():
    seeds = [line.strip() for line in SEEDS.read_text(encoding="utf-8-sig").splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    if not seeds:
        raise ValueError("No archive URLs found")
    OUTPUT.mkdir(exist_ok=True)
    total = (len(seeds) + BATCH_SIZE - 1) // BATCH_SIZE
    for batch in range(total):
        stem = f"batch-{batch + 1:03d}"
        finished = OUTPUT / f"{stem}.jsonl"
        if finished.exists():
            print(f"{stem}/{total}: already finished", flush=True)
            continue
        partial = OUTPUT / f"{stem}.partial.jsonl"
        if partial.exists():
            number = 1
            while (OUTPUT / f"{stem}.interrupted-{number:03d}.jsonl").exists():
                number += 1
            partial.rename(OUTPUT / f"{stem}.interrupted-{number:03d}.jsonl")
        seed_file = OUTPUT / f"{stem}.urls.txt"
        seed_file.write_text("\n".join(seeds[batch * BATCH_SIZE:(batch + 1) * BATCH_SIZE]) + "\n", encoding="utf-8")
        failures = OUTPUT / f"{stem}.failures.jsonl"
        command = [sys.executable, "-m", "scrapy", "runspider", "scripts/news_spider.py",
                   "-a", f"urls_file={seed_file}", "-a", "mode=archive",
                   "-a", f"failures_file={failures}", "-O", str(partial)]
        print(f"Starting {stem}/{total}", flush=True)
        result = subprocess.run(command, cwd=ROOT, check=False)
        if result.returncode:
            print(f"{stem} failed with exit code {result.returncode}; run this command again to resume.", flush=True)
            return result.returncode
        if not partial.exists():
            raise RuntimeError(f"Scrapy did not create {partial}")
        partial.rename(finished)
        print(f"Finished {stem}/{total}", flush=True)
    print(f"All batches completed. Results and any failed URLs: {OUTPUT}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
