"""Show product runner wall times, including setup and failed phases."""

import json
import re
import sys
from datetime import datetime


def seconds(record):
    if record.get("conclusion") == "skipped":
        return None
    if not record.get("started_at") or not record.get("completed_at"):
        return None
    start = datetime.fromisoformat(record["started_at"])
    return int((datetime.fromisoformat(record["completed_at"]) - start).total_seconds())


def duration(record):
    elapsed = seconds(record)
    return "-" if elapsed is None else f"{elapsed}s"


def summary(pages):
    rows = []
    for page in pages:
        for job in page["jobs"]:
            match = re.fullmatch(r"Vet and race / (shared packages|[A-Za-z0-9_.-]+)", job["name"])
            if not match:
                continue
            steps = {step["name"]: step for step in job.get("steps") or []}
            status = job["conclusion"] or job["status"]
            if status == "failure":
                for name in ("Vet", "Race tests"):
                    if steps.get(name, {}).get("conclusion") == "failure":
                        status = f"{name} failed"
            row = (
                match[1], status,
                duration(steps.get("Restore the shared race build", {})),
                duration(steps.get("Vet", {})),
                duration(steps.get("Race tests", {})),
                duration(job),
            )
            rows.append((seconds(job) or 0, "| " + " | ".join(row) + " |"))

    if not rows:
        return "No product timings available."
    return "\n".join([
        "## Product runners",
        "",
        "Total includes setup and cleanup. Concurrent jobs overlap.",
        "",
        "| Product | Result | Race cache restore | Vet | Race | Total |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
        *(row for _, row in sorted(rows, reverse=True)),
    ])


if __name__ == "__main__":
    print(summary(json.load(sys.stdin)))
