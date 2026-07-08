import argparse
from typing import List, Dict

# Import ONLY the high-level abstractions that an agent receives.  No direct SQL
# is permitted – everything must go through the public toolbox so that the
# ground-truth script mirrors a legitimate reasoning path.
from tools_augmented import (
    list_share_programs,
    get_periods_for_program,
    get_transaction_details,
)


###############################################################################
# Helper functions that *combine* the tools – mirroring how an agent is
# expected to chain calls together.
###############################################################################

def select_2018_share_program() -> str:
    """Return the name of the *first* repurchase programme that contains the
    substring "2018".  The augmented dataset currently has exactly one such
    programme ("2018 Share Repurchase Authorisation"), but the helper is
    written generically so it keeps working if future datasets add more
    programmes.
    """
    for prog in list_share_programs():
        if "2018" in prog:
            return prog
    raise ValueError("No 2018-era share programme found – dataset changed?")


def locate_october_period(program_name: str) -> str:
    """Within *program_name*, find and return the exact period label that starts
    with the word "October" (case-insensitive).  This avoids hard-coding the
    precise label and therefore stays robust even if the DB switches to, say,
    "Oct 2018" in a future revision.
    """
    for label in get_periods_for_program(program_name):
        if label.lower().startswith("october"):
            return label
    raise ValueError("October period not found for programme: " + program_name)


def compute_total_outflow(period_label: str) -> int:
    """Sum *price × shares* across **all** repurchase transactions in
    `period_label` and truncate to whole US dollars, matching the convention
    observed in SEC filings.
    """
    transactions: List[Dict[str, float]] = get_transaction_details(period_label)

    total_cost = 0.0
    for tx in transactions:
        shares = int(tx["shares"])
        price  = float(tx["price_per_share"])
        total_cost += shares * price

    return int(total_cost)  # e.g. 90,287,877.58 → 90287877


###############################################################################
# Entry-point expected by the evaluation harness
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Ground-truth plan using augmented tools")
    parser.add_argument("--output", required=True, help="File where the final answer is written")
    args = parser.parse_args()

    # 1️⃣  Identify the relevant repurchase programme ----------------------
    programme = select_2018_share_program()

    # 2️⃣  Locate the October 2018 accounting period -----------------------
    october_period = locate_october_period(programme)

    # 3️⃣  Aggregate transaction-level data to obtain the cash out-flow ----
    answer = compute_total_outflow(october_period)

    # 4️⃣  Persist the answer for downstream checks ------------------------
    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
