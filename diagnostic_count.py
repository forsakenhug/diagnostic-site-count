"""Count file:line:column records rather than physical lines in diagnostic text."""
import argparse
import json
import re
from pathlib import Path
import sys

HEADER = re.compile(r"^((?:[A-Za-z]:[\\/])?[^:\s][^:\r\n]*?):([1-9][0-9]*):([1-9][0-9]*):(?:[ \t].*|)$")
SUMMARY = re.compile(r"^Nested calls: (?:(0|[1-9][0-9]*) found|(none))$")


def parse(log, suffixes=(), nested_calls=False):
    rows = []
    declared = None
    for number, line in enumerate(log.splitlines(), 1):
        summary = SUMMARY.fullmatch(line)
        if nested_calls and summary:
            if declared is not None:
                raise ValueError("multiple Nested calls summaries")
            declared = int(summary[1] or 0)
            continue
        header = HEADER.fullmatch(line)
        if header:
            if suffixes and not header[1].casefold().endswith(suffixes):
                continue
            if declared is not None:
                raise ValueError("diagnostic after Nested calls summary")
            rows.append({"path": header[1], "line": int(header[2]), "column": int(header[3]), "log_line": number})
    if nested_calls and declared is None:
        raise ValueError("missing Nested calls summary; scanner output may be incomplete")
    return {"count": len(rows), "declared": declared, "sites": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", help="UTF-8 diagnostic log or '-' for UTF-8 stdin")
    p.add_argument("--suffix", action="append", default=[], help="only count headers with this path suffix")
    p.add_argument("--nested-calls", action="store_true", help="require and compare the Test-NestedCalls summary")
    a = p.parse_args()
    try:
        raw = sys.stdin.buffer.read() if a.log == "-" else Path(a.log).read_bytes()
        data = parse(raw.decode("utf-8-sig"), tuple(s.casefold() for s in a.suffix), a.nested_calls)
        print(json.dumps(data, ensure_ascii=True))
        return int(a.nested_calls and data["count"] != data["declared"])
    except (OSError, ValueError) as error:
        p.exit(2, f"input error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
