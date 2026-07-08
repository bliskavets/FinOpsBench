import argparse

from tools import (
    get_state_local_tax_percentage,
    compute_percentage_change,
    format_as_percent,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage decrease of state and local income taxes after federal income tax effects from 2002 to 2003."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be stored."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Fetch the needed numerical inputs through the provided tools.
    # ------------------------------------------------------------------
    pct_2002 = get_state_local_tax_percentage(2002)
    pct_2003 = get_state_local_tax_percentage(2003)

    # ------------------------------------------------------------------
    # 2. Compute the year-over-year percentage change (decrease).
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(pct_2002, pct_2003)

    # ------------------------------------------------------------------
    # 3. Convert the numeric result into the desired human-readable format.
    # ------------------------------------------------------------------
    answer = format_as_percent(pct_change, decimals=1)

    # ------------------------------------------------------------------
    # 4. Persist the answer so the grader can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()