import argparse
from pathlib import Path

# Import the richer tool-set that operates on the augmented DB
from tools_augmented import (
    get_metric_value_in_millions_usd,
)


def compute_rental_expense_ratio(db_path: Path) -> float:
    """Return the ratio of rental-expense (net) 2005 vs 2004 in USD millions."""
    expense_2005 = get_metric_value_in_millions_usd("rental_expense_net", 2005, db_path=db_path)
    expense_2004 = get_metric_value_in_millions_usd("rental_expense_net", 2004, db_path=db_path)

    if expense_2004 == 0:
        raise ZeroDivisionError("Rental expense for 2004 is zero; cannot compute ratio.")

    return expense_2005 / expense_2004


def main():
    parser = argparse.ArgumentParser(
        description="Compute rental-expense ratio (2005 / 2004) using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the numeric answer to")
    parser.add_argument(
        "--db_path",
        default="synthetic_finance.db",
        help="Path to the augmented SQLite database file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    ratio = compute_rental_expense_ratio(Path(args.db_path))

    # Round to 2 decimal places as in reference answer
    ratio_rounded = round(ratio + 1e-8, 2)

    with open(args.output, "w") as f:
        f.write(str(ratio_rounded))


if __name__ == "__main__":
    main()
