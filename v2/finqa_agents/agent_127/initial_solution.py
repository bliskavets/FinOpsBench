import argparse
import re


def extract_value(row_line: str, col_idx: int) -> int:
    """Helper to pull *integer* value from a markdown table row.

    Args:
        row_line: the full markdown-table row as a string
        col_idx: 0-based index of the *value* column to extract **after** the
                  row header. In our table the first numeric column (2009)
                  is index 0.
    Returns:
        Integer representation of the value found. Dollar signs, commas and
        other decorations are stripped away first.
    """
    # Split on pipe, drop the first empty chunk (because each row starts with
    # a leading '|') and also strip whitespace around each cell.
    cells = [c.strip() for c in row_line.split('|')[1:]]  # skip leading empty

    if col_idx >= len(cells):
        raise IndexError("Requested column index outside the row length")

    raw = cells[col_idx]
    # Keep minus sign and digits only
    numeric = re.sub(r"[^0-9\-]", "", raw)
    if numeric == "":
        raise ValueError(f"Could not parse numeric value from cell: '{raw}'")

    return int(numeric)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Hard-coded excerpt of the scenario's table (we are *not* exposing it
    # to the eventual LLM agent – this is only for ground-truth generation).
    # ------------------------------------------------------------------
    table_text = """
|in millions of dollars|2009|2008 ( 1 )|2007 ( 1 )|
|-|-|-|-|
|allowance for loan losses at beginning of year|$ 29616|$ 16117|$ 8940|
|gross credit losses|-32784 ( 32784 )|-20760 ( 20760 )|-11864 ( 11864 )|
|gross recoveries|2043|1749|1938|
|net credit ( losses ) recoveries ( ncls )|$ -30741 ( 30741 )|$ -19011 ( 19011 )|$ -9926 ( 9926 )|
|ncls|$ 30741|$ 19011|$ 9926|
|net reserve builds ( releases )|5741|11297|6550|
|net specific reserve builds ( releases )|2278|3366|356|
|total provision for credit losses|$ 38760|$ 33674|$ 16832|
|other net ( 2 )|-1602 ( 1602 )|-1164 ( 1164 )|271|
|allowance for loan losses at end of year|$ 36033|$ 29616|$ 16117|
|allowance for credit losses on unfunded lending commitments at beginning of year ( 3 )|$ 887|$ 1250|$ 1100|
|provision for unfunded lending commitments|244|-363 ( 363 )|150|
|allowance for credit losses on unfunded lending commitments at end of year ( 3 )|$ 1157|$ 887|$ 1250|
|total allowance for loans leases and unfunded lending commitments|$ 37190|$ 30503|$ 17367|
    """

    # Locate the row we are interested in (case-insensitive search)
    target_key = "allowance for loan losses at beginning of year"
    target_row = None
    for ln in table_text.splitlines():
        if target_key in ln.lower():
            target_row = ln
            break

    if target_row is None:
        raise RuntimeError("Could not locate the 'allowance for loan losses at beginning of year' row in table excerpt.")

    # Column indices: 0 => 2009, 1 => 2008 – because we trimmed the leading header cell.
    value_2009 = extract_value(target_row, 0)
    value_2008 = extract_value(target_row, 1)

    # Compute % change
    pct_change = (value_2009 - value_2008) / value_2008 * 100
    pct_change = int(round(pct_change))  # nearest whole percent as in sample answer

    answer = f"{pct_change}%"  # Should yield "84%"

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
