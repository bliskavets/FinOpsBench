import argparse
from pathlib import Path

# Import ONLY the high-level helper tools that an agent would have access to.
from tools import (
    get_most_recent_years,
    get_pre_tax_catastrophe_loss,
)


def compute_total_last_n_years(n: int = 3) -> float:
    """Compute the total pre-tax catastrophe losses for the most recent *n* years.

    The function uses the abstraction layer (tools.py) and does **not** access the
    database directly.  It purposefully performs multiple tool calls so that the
    reasoning chain remains visible and multi-hop:

    1. Ask the helper for the *n* most recent calendar years.
    2. For each returned year, ask the helper for the corresponding loss figure.
    3. Sum the individual losses.
    """
    years = get_most_recent_years(n)
    total_loss = 0.0

    for yr in years:
        loss = get_pre_tax_catastrophe_loss(yr)
        if loss is None:
            raise ValueError(f"No catastrophe loss data found for year {yr}")
        total_loss += loss

    return total_loss


def main():
    parser = argparse.ArgumentParser(description="Compute answer for catastrophe-loss question.")
    parser.add_argument("--output", type=Path, required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer_value = compute_total_last_n_years(3)
    # The expected formatting from the initial_solution is a plain number as string
    answer_str = f"{answer_value}"

    # Ensure parent dir exists
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(answer_str)


if __name__ == "__main__":
    main()
