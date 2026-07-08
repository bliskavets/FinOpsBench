import argparse

# Import the abstractions ("tools") that the agent will also receive
from tools import (
    get_personal_injury_expense,
    get_personal_injury_accrued_liability,
    compute_ratio,
)


def solve() -> str:
    """Return the answer to the question as a formatted string."""
    # 1) Fetch the 2006 expense (denominator)
    expense_2006 = get_personal_injury_expense(2006)

    # 2) Fetch the 2006 accrued liability (numerator)
    liability_2006 = get_personal_injury_accrued_liability(2006)

    # 3) Compute the ratio and format to two decimals
    ratio = compute_ratio(liability_2006, expense_2006, decimals=2)

    # Convert to a string with two-decimal formatting exactly as expected
    return f"{ratio:.2f}"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of accrued liabilities to actual expenses for 2006 using provided tools",
    )
    parser.add_argument("--output", required=True, help="File where the answer should be written.")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
