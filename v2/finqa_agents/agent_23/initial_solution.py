#!/usr/bin/env python3
"""
initial_solution.py

Parses the given scenario description to calculate the net notional amount of
purchases and sales accounted for under SFAS 140 in 2003.
The net amount equals purchases – sales (both in US$ billions).
The script writes the resulting value as a string to the file provided via
--output.

NOTE: We keep the code intentionally simple and self-contained. It relies only
on Python's standard library and the hard-coded scenario description that was
supplied in the assignment prompt.
"""

import argparse
import re
from pathlib import Path

SCENARIO_TEXT = """
notes to consolidated financial statements j.p .
morgan chase & co .
98 j.p .
morgan chase & co .
/ 2003 annual report securities financing activities jpmorgan chase enters into resale agreements , repurchase agreements , securities borrowed transactions and securities loaned transactions primarily to finance the firm 2019s inventory positions , acquire securities to cover short positions and settle other securities obligations .
the firm also enters into these transactions to accommodate customers 2019 needs .
securities purchased under resale agreements ( 201cresale agreements 201d ) and securities sold under repurchase agreements ( 201crepurchase agreements 201d ) are generally treated as collateralized financing transactions and are carried on the consolidated bal- ance sheet at the amounts the securities will be subsequently sold or repurchased , plus accrued interest .
where appropriate , resale and repurchase agreements with the same counterparty are reported on a net basis in accordance with fin 41 .
jpmorgan chase takes possession of securities purchased under resale agreements .
on a daily basis , jpmorgan chase monitors the market value of the underlying collateral received from its counterparties , consisting primarily of u.s .
and non-u.s .
govern- ment and agency securities , and requests additional collateral from its counterparties when necessary .
similar transactions that do not meet the sfas 140 definition of a repurchase agreement are accounted for as 201cbuys 201d and 201csells 201d rather than financing transactions .
these transactions are accounted for as a purchase ( sale ) of the underlying securities with a forward obligation to sell ( purchase ) the securities .
The forward purchase ( sale ) obligation , a derivative , is recorded on the consolidated balance sheet at its fair value , with changes in fair value recorded in trading revenue .
Notional amounts of these transactions accounted for as purchases under sfas 140 were $ 15 billion and $ 8 billion at december 31 , 2003 and 2002 , respectively .
Notional amounts of these transactions accounted for as sales under sfas 140 were $ 8 billion and $ 13 billion at december 31 , 2003 and 2002 , respectively .
"""


def extract_amount(pattern: str, text: str) -> int:
    """Return the first integer captured by *pattern* in *text*.

    The *pattern* must contain exactly one capture group for the amount we need.
    The search is done case-insensitively and across line breaks.
    """
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError(f"Could not find pattern: {pattern}")
    return int(match.group(1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Regular expressions to capture the 2003 notional amounts for purchases and sales.
    purchases_pattern = r"purchases\s+under\s+sfas\s+140\s+were\s+\$\s*(\d+)\s*billion[^\n]*?2003"
    sales_pattern = r"sales\s+under\s+sfas\s+140\s+were\s+\$\s*(\d+)\s*billion[^\n]*?2003"

    purchases_2003 = extract_amount(purchases_pattern, SCENARIO_TEXT)
    sales_2003 = extract_amount(sales_pattern, SCENARIO_TEXT)

    net_amount = purchases_2003 - sales_2003  # in US$ billions

    # Write the answer as a plain string.
    Path(args.output).write_text(str(net_amount))


if __name__ == "__main__":
    main()
