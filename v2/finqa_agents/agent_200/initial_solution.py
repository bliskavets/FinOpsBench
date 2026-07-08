import argparse
import re

# Initial solution script for computing the answer for the question:
# "what is the total in millions of current assets acquired?"
#
# We rely ONLY on the information available in the scenario description + the
# table reproduced below.  The script reconstructs the table as a python data
# structure, extracts the rows that represent *current assets* and then sums
# their numeric values.
#
# The rows that qualify as current assets, according to conventional financial
# statement presentation and the wording used in the provided disclosure, are:
#   - cash
#   - accounts receivable
#   - inventory
#   - other current assets
#
# All figures are already expressed "in millions" in the disclosure, so the
# arithmetic is performed directly on the numbers appearing in the table.

RAW_TABLE = [
    ("cash", "$ 116"),
    ("accounts receivable", "278"),
    ("inventory", "124"),
    ("other current assets", "41"),
    ("property plant and equipment", "2549"),
    ("intangible assets subject to amortization", "166"),
    ("intangible assets 2014indefinite-lived", "5"),
    ("regulatory assets", "201"),
    ("other noncurrent assets", "58"),
    ("current liabilities", "-401 ( 401 )"),
    ("non-recourse debt", "-1255 ( 1255 )"),
    ("deferred taxes", "-558 ( 558 )"),
    ("regulatory liabilities", "-117 ( 117 )"),
    ("other noncurrent liabilities", "-195 ( 195 )"),
    ("redeemable preferred stock", "-18 ( 18 )"),
    ("net identifiable assets acquired", "994"),
    ("goodwill", "2489"),
    ("net assets acquired", "$ 3483"),
]

CURRENT_ASSET_KEYS = {
    "cash",
    "accounts receivable",
    "inventory",
    "other current assets",
}

def clean_number(raw: str) -> int:
    """Convert the various textual number formats found in the RAW_TABLE into an int.

    The input can contain:
        - dollar sign / commas / parentheses
        - extra annotation such as "( 401 )" after the figure
    Only the leading signed numeric portion is relevant.
    """
    # Remove dollar signs and commas first
    raw = raw.replace("$", "").replace(",", "").strip()

    # There are cases like "-401 ( 401 )" – we only want the first token
    first_token = raw.split()[0]

    # At this point it could be something like "-401" or "116" or "(125)"
    # Handle parentheses indicating negative numbers: (125)
    if first_token.startswith("(") and first_token.endswith(")"):
        first_token = "-" + first_token[1:-1]

    # Finally, cast to int
    try:
        return int(first_token)
    except ValueError:
        # As a fallback, strip every non-digit except the leading minus sign
        cleaned = re.sub(r"[^0-9-]", "", first_token)
        return int(cleaned)


def compute_total_current_assets() -> int:
    total = 0
    for label, raw_value in RAW_TABLE:
        if label.lower().strip() in CURRENT_ASSET_KEYS:
            total += clean_number(raw_value)
    return total


def main():
    parser = argparse.ArgumentParser(description="Compute total current assets (in millions).")
    parser.add_argument("--output", required=True, help="Path to the output file where answer will be written")
    args = parser.parse_args()

    result = compute_total_current_assets()

    # Write the answer as a string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(result))

if __name__ == "__main__":
    main()