from pathlib import Path

import tiktoken

from registry.registry import PromptRegistry


ENCODING = tiktoken.get_encoding("cl100k_base")
registry = PromptRegistry()
rows = []

print("Prompt inventory (cl100k_base approximation)")
for item in registry.list():
    entry = registry.get(item["id"], item["version"])
    count = len(ENCODING.encode(entry["template"]))
    rows.append((item["id"], item["version"], count))
    print(f"{item['id']:24} {item['version']:7} {count:5} tokens")

total = sum(row[2] for row in rows)
print(f"TOTAL across versions: {total} tokens")
print(f"Minimum prompt version: {min(row[2] for row in rows)} tokens")

if total < 4000:
    raise SystemExit("FAIL: registry contains fewer than 4000 tokens")
if min(row[2] for row in rows) < 500:
    raise SystemExit("FAIL: at least one prompt version is below 500 tokens")
