import argparse
from tools import get_pre_tax_catastrophe_loss, list_available_catastrophe_years


def accumulate_losses(start_year: int, end_year: int) -> float:
    """Accumulate pre-tax catastrophe losses (in millions) for a year range.

    The function validates that every required year exists in the database and
    then sums the individual annual figures by repeatedly calling the tool
    `get_pre_tax_catastrophe_loss`.
    """
    available_years = set(list_available_catastrophe_years())
    required_years = set(range(start_year, end_year + 1))

    missing = required_years - available_years
    if missing:
        raise ValueError(
            f"Cannot compute accumulated losses – missing data for years: {sorted(missing)}"
        )

    total = 0.0
    for yr in range(start_year, end_year + 1):
        loss_for_year = get_pre_tax_catastrophe_loss(yr)
        total += loss_for_year
    return total


def main():
    parser = argparse.ArgumentParser(description="Compute accumulated catastrophe losses 2010-2013")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    total_loss = accumulate_losses(2010, 2013)

    # Format with two decimal places to match expected output formatting
    answer = f"{total_loss:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
