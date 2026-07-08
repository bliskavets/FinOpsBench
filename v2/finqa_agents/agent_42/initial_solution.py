import argparse
import re
import textwrap

"""Initial solution script.

Parses the hard-coded scenario text, extracts VIE and total revenue for 2003,
computes the percentage contribution of VIE revenues to total revenues and
writes the result to the path supplied via --output.
"""

SCENARIO_TEXT = textwrap.dedent(
    """
    j.p .
    morgan chase & co .
    / 2003 annual report 49 off 2013balance sheet arrangements and contractual cash obligations special-purpose entities special-purpose entities ( 201cspes 201d ) , special-purpose vehicles ( 201cspvs 201d ) , or variable-interest entities ( 201cvies 201d ) , are an important part of the financial markets , providing market liquidity by facili- tating investors 2019 access to specific portfolios of assets and risks .
    [...] 
    ----
    Table:

    |year ended december 31 2003 ( in millions )|year ended december 31 2003 vies|year ended december 31 2003 ( a )|year ended december 31 2003 spes|total|
    |-|-|-|-|-|
    |revenue|$ 79||$ 979|$ 1058|
    ----
    """
)

def extract_vie_and_total_revenue(table_text: str) -> tuple[float, float]:
    """Return (vie_revenue, total_revenue) extracted from the revenue row.

    Strategy:
        1. Locate the table row that starts with a pipe followed by the string
           "revenue" (case-insensitive).
        2. From that row, pull out every monetary amount that appears in the
           form "$ <number>".
        3. According to the table layout the *first* number corresponds to VIE
           revenue and the *last* number corresponds to *total* revenue.
    """
    # 1️⃣  Grab the revenue row (up to the line break).
    m = re.search(r"^\|\s*revenue.*$", table_text, flags=re.I | re.M)
    if not m:
        raise ValueError("Revenue row not found in supplied text.")
    revenue_row = m.group(0)

    # 2️⃣  Extract the dollar amounts.
    amounts = re.findall(r"\$\s*([0-9,.]+)", revenue_row)
    if len(amounts) < 2:
        raise ValueError("Did not capture enough dollar amounts from revenue row.")

    # 3️⃣  Convert to floats and pick the first (=VIE) and last (=total).
    numbers = [float(a.replace(",", "")) for a in amounts]
    vie_revenue = numbers[0]
    total_revenue = numbers[-1]
    return vie_revenue, total_revenue


def percentage(part: float, whole: float, decimals: int = 1) -> float:
    """Return `part/whole*100` rounded to the requested number of decimals."""
    return round(part / whole * 100, decimals)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute 2003 VIE revenue share.")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    vie_rev, total_rev = extract_vie_and_total_revenue(SCENARIO_TEXT)
    pct = percentage(vie_rev, total_rev, decimals=1)
    answer = f"{pct}%"  # format exactly as expected, e.g., "7.5%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
