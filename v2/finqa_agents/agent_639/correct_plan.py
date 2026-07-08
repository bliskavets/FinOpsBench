import argparse

# Import the public tools we created in step 3
from tools import get_obligation_amount_for_period, compute_percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Fetch the 2011 obligation amounts for the Bank subsidiary
    #    and for the consolidated Total from the synthetic database.
    # ------------------------------------------------------------------
    bank_2011 = get_obligation_amount_for_period("bank", "2011")
    total_2011 = get_obligation_amount_for_period("total", "2011")

    # ------------------------------------------------------------------
    # 2. Compute the percentage that Bank obligations represent of the
    #    Total obligations for 2011.  We want a whole-number percentage
    #    (e.g., "49%"), so we compute the precise percentage and then
    #    round to the nearest integer.
    # ------------------------------------------------------------------
    precise_pct = compute_percentage(bank_2011, total_2011, precision=2)  # 49.06 …
    rounded_pct = round(precise_pct)  # 49

    answer = f"{rounded_pct}%"  # "49%"

    # ------------------------------------------------------------------
    # 3. Persist the answer so that the autograder can pick it up.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()