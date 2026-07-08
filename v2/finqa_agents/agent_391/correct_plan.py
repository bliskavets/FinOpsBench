import argparse
from typing import Optional

# Import the abstractions the agent will have access to.
from tools import (
    get_glass_segment_net_sales,
    get_glass_segment_income_from_operations,
    list_available_glass_segment_years,
)


# ---------------------------------------------------------------------------
# Helper (domain-specific) logic
# ---------------------------------------------------------------------------

def compute_operating_income_return_on_sales(target_year: int) -> Optional[str]:
    """Compute *Operating Income Return on Sales* for the discontinued glass
    segment in the supplied fiscal year.

    Operating Income Return on Sales (sometimes simply called *operating
    margin*) is defined as:

        (Income from operations) / (Net sales) * 100

    Both numerator and denominator are expressed in the same units (here: USD
    millions), therefore the resulting percentage is unit-less.

    Parameters
    ----------
    target_year : int
        The fiscal year we are interested in (e.g., 2016).

    Returns
    -------
    Optional[str]
        The return on sales expressed as a *string* rounded to a single
        decimal place and suffixed with a percent sign (e.g., "12.2%") or
        ``None`` if the calculation cannot be performed because one of the two
        figures is missing.
    """
    # --- 1. Guard: make sure the year is present in the DB ------------------
    available_years = list_available_glass_segment_years()
    if target_year not in available_years:
        return None  # Data unavailable

    # --- 2. Retrieve the two required accounting figures -------------------
    net_sales = get_glass_segment_net_sales(target_year)
    income_from_ops = get_glass_segment_income_from_operations(target_year)

    if net_sales is None or income_from_ops is None or net_sales == 0:
        return None  # Cannot compute ratio safely

    # --- 3. Compute the metric ---------------------------------------------
    ros = (income_from_ops / net_sales) * 100.0
    ros_rounded = round(ros, 1)

    return f"{ros_rounded}%"


# ---------------------------------------------------------------------------
# CLI entry point (mirrors the contract used across all pipeline stages)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Determine operating income return on sales for the discontinued glass segment in 2016 using the high-level tools layer."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the answer string will be written.",
    )
    args = parser.parse_args()

    # We are interested specifically in 2016 for this task.
    answer = compute_operating_income_return_on_sales(2016)

    # Persist the answer so that the evaluation harness can pick it up.
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer if answer is not None else "N/A")


if __name__ == "__main__":
    main()
