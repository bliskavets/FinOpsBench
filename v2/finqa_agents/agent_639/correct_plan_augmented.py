import argparse

# Import the minimal subset of augmented tools that are truly necessary
from tools_augmented import fetch_obligation_amount, calculate_percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Obtain 2011 obligation amounts for the Bank subsidiary and
    #         for the consolidated Total entity from the augmented DB.
    # ------------------------------------------------------------------
    bank_obl_2011 = fetch_obligation_amount("bank", "2011")
    total_obl_2011 = fetch_obligation_amount("total", "2011")

    # ------------------------------------------------------------------
    # Step 2: Compute what percentage the bank obligation represents of
    #         the total obligation.  We need a whole-number percentage
    #         for the final answer.
    # ------------------------------------------------------------------
    pct = calculate_percentage(bank_obl_2011, total_obl_2011, precision=2)
    pct_rounded = round(pct)  # 49.06… -> 49

    answer = f"{pct_rounded}%"

    # ------------------------------------------------------------------
    # Step 3: Persist the answer so that the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
