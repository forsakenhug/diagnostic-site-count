# Diagnostic Site Count

Count source locations in diagnostic logs rather than physical lines. A nested expression can wrap to more than one line while the scanner still reported one site.

```sh
python diagnostic_count.py nested-calls.log --suffix .cs --nested-calls
```

This reads a UTF-8 log, recognizes headers starting in column one as `file:line:column: message`, and emits JSON including the printed location, diagnostic count, and each record’s line in the log. It handles both relative paths and Windows drive prefixes. Use `-` to read stdin. In `--nested-calls` mode it requires a final scanner count (or `Nested calls: none`) and exits 1 if the two counts disagree. Exit 2 indicates unreadable, incomplete, or unsupported input. Exit 0 only means the records were counted; it does not imply your scanner found zero issues.

It does not run the scanner, interpret ANSI color sequences, deduplicate occurrences, or classify source snippets that masquerade as headers. Prefer a scanner’s native JSON output if it has one. Run `python -m unittest -v`.

## Compare a fast run with a fresh baseline

    python diagnostic_count.py incremental.log --compare fresh.log --suffix .py

Use file/line/column output in both runs (for mypy, add
`--show-column-numbers`). Compare the same snapshot with the same path style
and diagnostic options. Exit 1 means a recognized location or its occurrence
count differs. The output lists `missing` and `unexpected` sites, not
diagnostic text. Exit 0 means the recognized sites match; check that both
runs completed before trusting the comparison. Cannot be combined with
`--nested-calls`.
