import argparse
import re
from typing import List, Dict

# ---------------------------------------------------------------------------
#  📄  Raw table copied from the PDF-like disclosure fragment
# ---------------------------------------------------------------------------
RAW_TABLE = """
shares issued | treasury shares | shares outstanding | description
376832 | 2014 | 376832 | balance at december 29 2013
178 | 2014 | 178 | exercise of stock options issuance of other stock awards and other
377010 | 2014 | 377010 | balance at december 28 2014
20480 | 2014 | 20480 | exercise of warrants
221666 | 2014 | 221666 | issuance of common stock to sponsors
592898 | 2014 | 592898 | acquisition of kraft foods group inc .
2338 | -413 ( 413 ) | 1925 | exercise of stock options issuance of other stock awards and other
1214392 | -413 ( 413 ) | 1213979 | balance at january 3 2016
4555 | -2058 ( 2058 ) | 2497 | exercise of stock options issuance of other stock awards and other
1218947 | -2471 ( 2471 ) | 1216476 | balance at december 31 2016
"""

###############################################################################
#                               Helper functions                              #
###############################################################################

def parse_table(raw: str) -> List[Dict[str, str]]:
    """Very lightweight pipe-delimited parser for the embedded disclosure.

    We *ignore* the header row and keep each data row as a dict with four
    textual fields.
    """
    rows: List[Dict[str, str]] = []
    for line in raw.strip().splitlines():
        if not line.strip():
            continue  # skip blank lines
        parts = [p.strip() for p in line.split('|')]
        if len(parts) < 4:
            continue  # malformed row – ignore
        shares_issued, treasury, outstanding, desc = parts[:4]

        # Skip the header row or any row whose first column is non-numeric.
        if not re.match(r"^-?\d+([, ]?\d+)*$", shares_issued):
            continue

        rows.append(
            {
                "shares_issued": shares_issued,
                "treasury": treasury,
                "shares_outstanding": outstanding,
                "description": desc.lower(),
            }
        )
    return rows


def extract_year(description: str) -> int:
    """Extract the first 4-digit year from *description* or fall back to 2015."""
    match = re.search(r"(20\d{2})", description)
    if match:
        return int(match.group(1))
    # For rows that do not state a year explicitly we default to 2015 –
    # these lines sit between 2014 and 2016 balance snapshots in the filing.
    return 2015


def is_balance_row(description: str) -> bool:
    """Identify rows that are *balance* snapshots rather than issuance events."""
    return description.startswith("balance")


def clean_int(value: str) -> int:
    """Convert strings such as "2,338" or "-2471 ( 2471 )" to integers.

    We keep only the *first* integer encountered, strip commas/spaces and cast.
    """
    value = value.replace(",", "").strip()
    nums = re.findall(r"-?\d+", value)
    return int(nums[0]) if nums else 0


def compute_total_shares(rows: List[Dict[str, str]], start_year: int, end_year: int) -> int:
    """Sum *issuance* between *start_year* and *end_year* (inclusive)."""
    total = 0
    for row in rows:
        if is_balance_row(row["description"]):
            continue  # skip snapshot rows
        year = extract_year(row["description"])
        if start_year <= year <= end_year:
            issued = clean_int(row["shares_issued"])
            total += issued
    return total

###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    rows = parse_table(RAW_TABLE)
    answer = compute_total_shares(rows, 2014, 2016)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
