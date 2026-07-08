import argparse
import re


def extract_table_numbers(table_str: str, row_name: str):
    """Return the numeric values (2013, 2012) for the specified row name.

    The markdown table rows look like::
        |stable value protection|24906|33512|

    We split each row on the pipe separator instead of relying on a fragile
    regex pattern so that spacing, currency symbols, etc. are handled more
    gracefully.
    """
    for raw_line in table_str.splitlines():
        line = raw_line.strip()
        if not line.startswith("|"):  # only interested in table rows
            continue

        # Remove the leading & trailing pipe then split
        cells = [cell.strip() for cell in line.strip("|\n").split("|")]
        if len(cells) < 3:
            continue  # header separator or malformed row

        if cells[0].lower() == row_name.lower():
            val_2013 = _clean_number(cells[1])
            val_2012 = _clean_number(cells[2])
            return val_2013, val_2012

    raise ValueError(f"Row '{row_name}' not found in the provided table.")


def _clean_number(value_str: str) -> float:
    """Convert a string like "$ 320,078" or "24906" to a float."""
    value_str = value_str.strip()
    # Remove anything that is *not* a digit, minus sign, or decimal point
    cleaned = re.sub(r"[^0-9.\-]", "", value_str)
    if cleaned == "":
        raise ValueError(f"Unable to parse numeric value from '{value_str}'.")
    return float(cleaned)


def compute_percentage_change(new: float, old: float) -> float:
    """Compute the percentage change from *old* to *new*.

    (new - old) / old * 100
    """
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description="Initial solution script: computes % change for stable value protection.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Markdown table extracted from the scenario description (hard-coded here
    # because, in this initial_solution script, we *do* have access to the raw
    # scenario text).
    table_markdown = """
|( in millions )|2013|2012|
|-|-|-|
|indemnified securities financing|$ 320078|$ 302341|
|stable value protection|24906|33512|
|asset purchase agreements|4685|5063|
|standby letters of credit|4612|4552|
"""

    # ------------------------------------------------------------------
    # 1️⃣  Extract the numeric values we need
    # ------------------------------------------------------------------
    amount_2013, amount_2012 = extract_table_numbers(table_markdown, "stable value protection")

    # ------------------------------------------------------------------
    # 2️⃣  Compute the percentage change
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(amount_2013, amount_2012)

    # Round to one decimal place as per expected answer format
    answer = f"{pct_change:.1f}%"

    # ------------------------------------------------------------------
    # 3️⃣  Persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
