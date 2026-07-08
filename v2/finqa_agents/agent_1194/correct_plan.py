import argparse

# ---------------------------------------------------------------------------
# We intentionally depend **solely** on the public tools defined in tools.py.
# No direct database access or hard-coding of results is allowed.  The two
# tools we need are:
#
#   1. fetch_grant_date_fair_value(year)        –> float
#   2. calculate_percentage_change(new, old)    –> float
# ---------------------------------------------------------------------------
from tools import (
    fetch_grant_date_fair_value,
    calculate_percentage_change,
)


# ---------------------------------------------------------------------------
# Core logic (deterministic, no LLMs involved)
# ---------------------------------------------------------------------------

def main() -> str:
    """Return the correct answer for the task as a string.

    Steps
    -----
    1. Retrieve the 2018 and 2017 grant-date fair values via the provided tool.
    2. Compute the percentage increase via the second tool.
    3. Round to one decimal place and append a percent sign, matching the
       formatting used in the benchmark’s gold answer.
    """

    fair_2018 = fetch_grant_date_fair_value(2018)
    fair_2017 = fetch_grant_date_fair_value(2017)

    pct_change = calculate_percentage_change(fair_2018, fair_2017)

    # Round to a single decimal place (e.g., 1.1) and append "%"
    answer = f"{round(pct_change, 1)}%"
    return answer


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    result = main()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(result)
