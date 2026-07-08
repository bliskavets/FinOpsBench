import argparse

# Import tools from tools.py
from tools import get_gross_margin_percentage, compute_difference


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path of the file to write the final answer")
    args = parser.parse_args()

    # STEP 1: Retrieve raw data using the dedicated DB-access tool.
    gm_2012 = get_gross_margin_percentage(2012)
    gm_2011 = get_gross_margin_percentage(2011)

    # STEP 2: Use a separate arithmetic tool to compute the year-over-year increase.
    increase = compute_difference(gm_2012, gm_2011)

    # STEP 3: Persist the answer (as a string) for downstream evaluation.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(increase))


if __name__ == "__main__":
    main()
