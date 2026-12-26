"""Count file:line:column records rather than physical lines in diagnostic text."""
import argparse
import json
import re
from pathlib import Path
import sys
from collections import Counter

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


def compare(observed, reference):
    def counts(result):
        return Counter((row["path"], row["line"], row["column"]) for row in result["sites"])

    def describe(counts_by_site):
        return [
            {"path": path, "line": line, "column": column, "occurrences": n}
            for (path, line, column), n in sorted(counts_by_site.items())
        ]

    seen, expected = counts(observed), counts(reference)
    return {"missing": describe(expected - seen), "unexpected": describe(seen - expected)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", help="UTF-8 diagnostic log or '-' for UTF-8 stdin")
    p.add_argument("--suffix", action="append", default=[], help="only count headers with this path suffix")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--nested-calls", action="store_true", help="require and compare the Test-NestedCalls summary")
    mode.add_argument("--compare", type=Path, metavar="REFERENCE", help="compare recognized sites against a second log")
    a = p.parse_args()
    try:
        raw = sys.stdin.buffer.read() if a.log == "-" else Path(a.log).read_bytes()
        suffixes = tuple(s.casefold() for s in a.suffix)
        data = parse(raw.decode("utf-8-sig"), suffixes, a.nested_calls)
        if a.compare:
            reference = parse(a.compare.read_bytes().decode("utf-8-sig"), suffixes)
            diff = compare(data, reference)
            print(json.dumps(diff, ensure_ascii=True))
            return int(bool(diff["missing"] or diff["unexpected"]))
        print(json.dumps(data, ensure_ascii=True))
        return int(a.nested_calls and data["count"] != data["declared"])
    except (OSError, ValueError) as error:
        p.exit(2, f"input error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
