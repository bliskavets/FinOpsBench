import argparse

# Import the high-level tools that encapsulate the database access.
from tools import (
    get_weighted_average_risk_free_rate,
    get_dividend_yield,
)


def compute_answer() -> str:
    """Compare risk-free rate and dividend yield and return 'yes' or 'no'."""

    risk_free = get_weighted_average_risk_free_rate()
    dividend = get_dividend_yield()

    if risk_free is None or dividend is None:
        raise RuntimeError(
            "Required financial assumptions are missing from the database."
        )

    return "yes" if risk_free > dividend else "no"


def main(output_path: str):
    answer = compute_answer()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan that solves the finance QA task using the provided tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    main(args.output)