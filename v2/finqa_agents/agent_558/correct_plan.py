import argparse

# Import the high-level helper functions ("tools") that wrap database access
from tools import get_rd_expense, calculate_percentage_change

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in Celanese's R&D expense from 2015 to 2016."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the answer string will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Fetch the required R&D expense figures (in USD millions)
    # ------------------------------------------------------------------
    rd_2015 = get_rd_expense(2015)
    rd_2016 = get_rd_expense(2016)

    # ------------------------------------------------------------------
    # 2. Compute the percentage change from 2015 → 2016
    #    (new − old) / old × 100
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(rd_2015, rd_2016)

    # ------------------------------------------------------------------
    # 3. Format the result to one decimal place and append the % sign
    # ------------------------------------------------------------------
    answer_str = f"{pct_change:.1f}%"  # expected: "-34.4%"

    # ------------------------------------------------------------------
    # 4. Persist the answer so that the evaluation harness can pick it up
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
