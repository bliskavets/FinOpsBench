import argparse
from tools import (
    list_available_fiscal_years,
    get_aro_amount,
    compute_percentage_change,
)


###############################################################################
# Correct plan (non-agentic)
###############################################################################

def main(out_path: str) -> None:
    """Compute by what percentage the ARO balance decreased from 2007-end to
    2008-end **using only the public tools**.

    Steps
    -----
    1. Inspect which fiscal years are available (demonstrative only).
    2. Pull the *start-of-year* 2008 amount (this equals the 2007 year-end
       balance, hence it serves as the "from" value of the comparison).
    3. Pull the *end-of-year* 2008 amount (the "to" value).
    4. Calculate the percentage change.
    5. Format with a single decimal place and a trailing percent sign.
    """
    # (1) – not strictly required, but showcases a possible first hop.
    _ = list_available_fiscal_years()

    # (2) and (3)
    start_val = get_aro_amount(2008, "start_of_year")
    end_val   = get_aro_amount(2008, "end_of_year")

    # (4)
    pct_change = compute_percentage_change(start_val, end_val)

    # (5) – round to one decimal place as in the reference answer
    answer = f"{round(pct_change, 1)}%"

    with open(out_path, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage decrease in ARO from 2007 to 2008 using tools.")
    parser.add_argument("--output", required=True, help="File path to write the computed answer")
    args = parser.parse_args()

    main(args.output)