import argparse
import re

TABLE = """|period|total number of shares purchased [a]|average price paid per share|total number of shares purchased as part of a publicly announcedplan or program [b]|maximum number of shares remaining under the plan or program [b]|
|-|-|-|-|-|
|oct . 1 through oct . 31|3501308|$ 92.89|3452500|23769426|
|nov . 1 through nov . 30|2901167|95.68|2876067|20893359|
|dec . 1 through dec . 31|3296652|104.30|3296100|17597259|
|total|9699127|$ 97.60|9624667|n/a|"""


def parse_table(table: str):
    """Return list of rows split into cells (excluding header and separator)."""
    rows = []
    # keep only lines that start with a vertical bar
    lines = [ln.strip() for ln in table.strip().splitlines() if ln.strip().startswith("|")]
    # skip the header (first) and separator (second) lines
    for ln in lines[2:]:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        rows.append(cells)
    return rows


def compute_december_share_percentage(rows):
    """Compute what percentage of the quarterly total was purchased in December."""
    dec_shares = None
    total_shares = None
    for r in rows:
        period = r[0].lower()
        # second column is the share count; remove potential commas and cast to int
        try:
            shares = int(re.sub(r"[^0-9]", "", r[1]))
        except ValueError:
            shares = None
        if "dec" in period:
            dec_shares = shares
        if period == "total":
            total_shares = shares
    if dec_shares is None or total_shares is None or total_shares == 0:
        raise ValueError("Could not determine share counts from the table")
    percentage = dec_shares / total_shares * 100
    # round to nearest whole number for display as a percentage string
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    rows = parse_table(TABLE)
    answer = compute_december_share_percentage(rows)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()