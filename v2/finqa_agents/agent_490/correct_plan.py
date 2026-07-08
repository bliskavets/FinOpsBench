import argparse

from tools import (
    get_outstanding_surety_bonds,
    round_down_to_nearest_50,
    calculate_ratio,
)


def main() -> None:
    """Follow the multi-step plan (using only the public tools) to
    compute the 2010/2009 surety-bond ratio requested in the question.
    """

    parser = argparse.ArgumentParser(description="Derive ratio of outstanding surety bonds: 2010 versus 2009.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    # 1. Pull the raw amounts (in USD millions) from the database
    amount_2010 = get_outstanding_surety_bonds(2010)
    amount_2009 = get_outstanding_surety_bonds(2009)

    # 2. Management discusses changes in $50-million bands – replicate that
    #    by rounding *down* the 2009 figure to the nearest $50-million mark.
    amount_2009_rounded = round_down_to_nearest_50(amount_2009)

    # 3. Compute the year-over-year ratio, rounded to two decimal places
    ratio = calculate_ratio(amount_2010, amount_2009_rounded, decimals=2)

    # 4. Persist the answer exactly as a string (e.g., "1.14")
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(ratio))


if __name__ == "__main__":
    main()
