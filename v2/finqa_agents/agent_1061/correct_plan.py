import argparse

from tools import get_operating_income, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage change in operating income from 2005 to 2006 using available tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Acquire the needed raw numbers via the dedicated DB-access abstraction
    op_income_2006 = get_operating_income(2006)
    op_income_2005 = get_operating_income(2005)

    if op_income_2006 is None or op_income_2005 is None:
        raise RuntimeError("Required operating income data not found in database.")

    # 2. Derive the metric of interest by re-using the arithmetic helper tool
    answer = calculate_percentage_change(op_income_2006, op_income_2005, digits=0)

    # 3. Persist the result so the evaluation framework can pick it up
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()