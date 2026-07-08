import argparse
import re

SCENARIO = """
application of specific accounting literature .
for the nonconsolidated proprietary tob trusts and qspe tob trusts , the company recognizes only its residual investment on its balance sheet at fair value and the third-party financing raised by the trusts is off-balance sheet .
the following table summarizes selected cash flow information related to municipal bond securitizations for the years 2008 , 2007 and 2006 : in billions of dollars 2008 2007 2006 .

|in billions of dollars|2008|2007|2006|
|-|-|-|-|
|proceeds from new securitizations|$ 1.2|$ 10.5|2014|
|cash flows received on retained interests and other net cash flows|0.5|2014|2014|
"""


def parse_markdown_table(markdown: str):
    """Very small markdown table parser that returns list of dicts keyed by header names."""
    lines = [ln.strip() for ln in markdown.splitlines() if ln.strip()]
    # find start of table (line containing | and header row)
    table_start = None
    for idx, line in enumerate(lines):
        if line.startswith("|") and "|" in line[1:]:
            # following line with dashes should exist
            if idx + 1 < len(lines) and set(lines[idx + 1].replace("|", "").strip()) <= {"-"}:
                table_start = idx
                break
    if table_start is None:
        return []
    header_line = lines[table_start]
    divider_line = lines[table_start + 1]
    data_lines = []
    for ln in lines[table_start + 2:]:
        if ln.startswith("|"):
            data_lines.append(ln)
        else:
            break
    headers = [h.strip() for h in header_line.strip("|").split("|")]
    rows = []
    for dl in data_lines:
        cells = [c.strip() for c in dl.strip("|").split("|")]
        # pad if necessary
        while len(cells) < len(headers):
            cells.append("")
        rows.append(dict(zip(headers, cells)))
    return rows


def get_numeric(value: str):
    """Convert string with possible $ and commas to float. Returns None if fails."""
    if not value or value.lower() in {"na", "n/a", "--"}:
        return None
    # remove $ and commas and spaces
    cleaned = re.sub(r"[ $,]", "", value)
    try:
        return float(cleaned)
    except ValueError:
        return None


def compute_change(rows):
    target_row = None
    for row in rows:
        if row.get("in billions of dollars", "").lower() == "proceeds from new securitizations":
            target_row = row
            break
    if target_row is None:
        raise ValueError("Target row not found in table")
    val_2008 = get_numeric(target_row.get("2008", ""))
    val_2007 = get_numeric(target_row.get("2007", ""))
    if val_2008 is None or val_2007 is None:
        raise ValueError("Required numeric values missing")
    change = val_2008 - val_2007
    # round to one decimal as appears in sample answer
    return round(change, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    rows = parse_markdown_table(SCENARIO)
    change = compute_change(rows)
    answer = str(change if change % 1 else int(change))
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()