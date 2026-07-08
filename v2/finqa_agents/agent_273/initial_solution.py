import argparse
import io
import csv

TABLE_MARKDOWN = """
||september2013|september2014|september2015|september2016|september2017|september2018|
|-|-|-|-|-|-|-|
|apple inc .|$ 100|$ 149|$ 173|$ 174|$ 242|$ 359|
|s&p 500 index|$ 100|$ 120|$ 119|$ 137|$ 163|$ 192|
|s&p information technology index|$ 100|$ 129|$ 132|$ 162|$ 209|$ 275|
|dow jones u.s . technology supersector index|$ 100|$ 130|$ 130|$ 159|$ 203|$ 266|
"""


def parse_markdown_table(markdown: str):
    """Parse the simple pipe-separated markdown table into a list of dicts.

    The first *data* row (after the initial header separator line starting with '|-')
    contains the header names. Columns after the first one are yearly labels.
    """
    lines = [ln.strip() for ln in markdown.strip().split("\n") if ln.strip()]
    # Remove the alignment row that starts with '|-'
    lines = [ln for ln in lines if not ln.startswith("|-")]

    # Convert pipe-separated lines to CSV so that the csv module can parse
    csv_buffer = io.StringIO()
    for ln in lines:
        # Remove leading & trailing pipe and split
        row = [cell.strip() for cell in ln.strip("|").split("|")]
        csv.writer(csv_buffer).writerow(row)
    csv_buffer.seek(0)

    reader = csv.reader(csv_buffer)
    rows = list(reader)

    header = rows[0][1:]  # skip the first empty column coming from the '||'
    data_rows = rows[1:]

    table = []
    for row in data_rows:
        entity = row[0].strip().lower()
        values = {header[i]: _to_number(row[i+1]) for i in range(len(header))}
        table.append({"entity": entity, **values})
    return table


def _to_number(cell: str):
    """Convert a cell like '$ 359' to float 359.0."""
    return float(cell.replace("$", "").strip())


def did_apple_outperform(table, date_col: str) -> bool:
    """Return True if Apple outperformed the S&P IT index in `date_col`."""
    apple_val = None
    it_val = None
    for row in table:
        if row["entity"] == "apple inc .":
            apple_val = row[date_col]
        elif row["entity"] == "s&p information technology index":
            it_val = row[date_col]
    if apple_val is None or it_val is None:
        raise ValueError("Required rows not found in table")
    return apple_val > it_val


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write answer")
    args = parser.parse_args()

    table = parse_markdown_table(TABLE_MARKDOWN)
    answer_bool = did_apple_outperform(table, "september2018")
    answer = "yes" if answer_bool else "no"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
