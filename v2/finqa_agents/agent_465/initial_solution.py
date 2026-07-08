import argparse
import re

SCENARIO = r"""
u.s .
equity securities and international equity securities categorized as level 1 are traded on active national and international exchanges and are valued at their closing prices on the last trading day of the year .
for u.s .
[... text truncated for brevity ...]
----
Table:

||2018|2019|2020|2021|2022|2023 2013 2027|
|-|-|-|-|-|-|-|
|qualified defined benefit pension plans|$ 2450|$ 2480|$ 2560|$ 2630|$ 2700|$ 14200|
|retiree medical and life insurance plans|180|180|180|180|180|820|
----
"""


def _extract_table_block(text: str) -> str:
    """Return the substring that represents the *markdown* table.

    We start right after the first line whose lowercase starts with "table" and
    stop before the subsequent "----" delimiter.
    """
    lines = text.splitlines()
    start = None
    for idx, ln in enumerate(lines):
        if ln.strip().lower().startswith("table"):
            start = idx + 1  # the table content starts on the *next* line
            break
    if start is None:
        raise ValueError("Could not locate the start of the table in the scenario text.")

    # Collect until we hit a line beginning with '----'
    collected = []
    for ln in lines[start:]:
        if ln.strip().startswith("----"):
            break
        if ln.strip():  # keep non-blank lines only
            collected.append(ln.rstrip())
    if not collected:
        raise ValueError("Failed to extract any table lines.")
    return "\n".join(collected)


def _parse_markdown_table(raw_table: str):
    """Parse a very simple pipe-delimited markdown table into a list of rows.

    We keep empty leading cells (e.g. the header's first blank) intact.
    """
    rows = []
    for ln in raw_table.splitlines():
        ln_strip = ln.rstrip()
        if not ln_strip.startswith("|"):
            continue  # skip any non-table junk
        # split keeps the *internal* empty item for '||' (leading blank cell)
        parts = [p.strip() for p in ln_strip.split("|")]
        # drop the very first and last element if they are artefacts of leading/ending pipe
        if parts and parts[0] == "":
            parts = parts[1:]
        if parts and parts[-1] == "":
            parts = parts[:-1]
        rows.append(parts)
    return rows


def _looks_like_dash_row(row):
    """Return True if the row is the separator row that contains only dashes."""
    return all(re.fullmatch(r"-*", cell) for cell in row)


def sanitize_money(cell: str) -> float:
    """Convert a cell that contains a dollar-amount (or just a number) to float."""
    cleaned = cell.replace("$", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        raise ValueError(f"Cannot convert cell '{cell}' to a float value.")


def compute_ratio():
    raw_table = _extract_table_block(SCENARIO)
    rows = _parse_markdown_table(raw_table)

    # Identify the header row (the first non-dash row that contains the year 2018)
    header_row = None
    for r in rows:
        if _looks_like_dash_row(r):
            continue
        if any("2018" in cell for cell in r):
            header_row = r
            break
    if header_row is None:
        raise ValueError("Unable to determine header row in the table.")

    # Map column indices to header text
    col_map = {idx: cell for idx, cell in enumerate(header_row) if cell}

    # Locate the data row for qualified defined benefit pension plans
    pension_row = None
    target_key = "qualified defined benefit pension plans"
    for r in rows:
        if r and r[0].lower().startswith(target_key):
            pension_row = r
            break
    if pension_row is None:
        raise ValueError("Could not find the pension plan data row.")

    amount_2018 = None
    amount_post_2023 = None
    for idx, cell in enumerate(pension_row[1:], start=1):  # skip the descriptor cell
        header_text = col_map.get(idx, "").lower()
        if "2018" in header_text:
            amount_2018 = sanitize_money(cell)
        # the last column aggregates 2023-2027; treat as post-2023
        if "2023" in header_text and "2027" in header_text:
            amount_post_2023 = sanitize_money(cell)

    if amount_2018 is None or amount_post_2023 is None:
        raise ValueError("Failed to locate the needed monetary figures.")

    ratio = amount_post_2023 / amount_2018
    return round(ratio, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute ratio of future benefit payments (post-2023 vs 2018).")
    parser.add_argument("--output", required=True, help="Path of the file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_ratio()
    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
