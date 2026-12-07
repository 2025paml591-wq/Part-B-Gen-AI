import csv
import json
from pathlib import Path


root = Path(__file__).resolve().parent / "results"
summaries = []
for path in sorted(root.glob("*/summary.json")):
    rows = json.loads(path.read_text(encoding="utf-8"))
    summaries.extend(rows)

if summaries:
    fieldnames = list(summaries[0])
    with (root / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summaries)
    (root / "summary.json").write_text(
        json.dumps(summaries, indent=2),
        encoding="utf-8",
    )
print(json.dumps(summaries, indent=2))
