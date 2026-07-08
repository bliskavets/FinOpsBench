import argparse
from tools import list_debt_maturities, compute_average


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average debt maturities for 2006-2010 (inclusive)."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1) Retrieve the (year, amount) pairs for the relevant period using the provided tool.
    start_year, end_year = 2006, 2010
    maturities = list_debt_maturities(start_year, end_year)

    # 2) Extract just the numeric amounts.
    amounts = [amt for _yr, amt in maturities]

    # 3) Compute the arithmetic mean using the helper tool.
    avg = compute_average(amounts)

    # 4) Format exactly as expected (one decimal place, e.g., "54.8").
    answer = f"{avg:.1f}" if avg % 1 else str(int(avg))

    # 5) Persist the answer so the evaluation system can pick it up.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
