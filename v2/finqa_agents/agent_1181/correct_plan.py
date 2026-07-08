import argparse
from tools import get_aoci_balance

"""correct_plan.py
This script implements the *deterministic* plan for answering the question:
    "what was the net three-year change in the AOCI balance for all derivatives
    and marketable securities?"

According to the report, the three-year horizon spans 31-Dec-2014 through
31-Dec-2017.  The net change is therefore:

    AOCI(2017) − AOCI(2014)

The required year-end balances are stored in the SQLite database created by
`synthetic_db_generator.py` and can be retrieved via the helper tools in
`tools.py`.
"""

START_YEAR = 2014
END_YEAR = 2017


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: fetch year-end AOCI balances (in thousands of USD)
    # ------------------------------------------------------------------
    start_balance = get_aoci_balance(START_YEAR)
    end_balance = get_aoci_balance(END_YEAR)

    # ------------------------------------------------------------------
    # Step 2: compute net change
    # ------------------------------------------------------------------
    net_change = end_balance - start_balance  # still in thousands USD

    # The expected answer format is a plain integer string (no commas)
    answer_str = str(net_change)

    # ------------------------------------------------------------------
    # Step 3: write result to requested output file
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
