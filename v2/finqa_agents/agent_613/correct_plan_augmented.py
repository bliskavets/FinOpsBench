import argparse

from tools_augmented import (
    get_segment_net_sales,
    get_consolidated_net_sales,
    compute_percentage,
)

# -----------------------------------------------------------------------------
# Constants that encode the analytical goal of the task
# -----------------------------------------------------------------------------
SEGMENT_NAME = "services_and_software"  # the business segment of interest
TARGET_YEAR = 2017                      # the financial year we analyse


def generate_answer() -> str:
    """Compute the percentage contribution of the Services & Software segment
    to consolidated Net Sales for the target year using the *augmented* tool
    set.  The function purposefully follows a multi-step path that mirrors how
    an agent is expected to reason about the problem.
    """
    # ---------------------------------------------------------------------
    # Step-1: Fetch the segment-specific Net Sales (numerator)
    # ---------------------------------------------------------------------
    services_sales = get_segment_net_sales(TARGET_YEAR, SEGMENT_NAME)

    # ---------------------------------------------------------------------
    # Step-2: Fetch the *official* consolidated Net Sales (denominator)
    #   We keep include_ancillary = False to avoid the trap of over-counting
    # ---------------------------------------------------------------------
    consolidated_sales = get_consolidated_net_sales(TARGET_YEAR, include_ancillary=False)

    # ---------------------------------------------------------------------
    # Step-3: Convert to percentage (rounded to one decimal place, e.g. 29.3%)
    # ---------------------------------------------------------------------
    percentage_str = compute_percentage(services_sales, consolidated_sales, decimals=1)

    return percentage_str


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer will be stored.",
    )
    args = parser.parse_args()

    answer = generate_answer()

    # Persist result to the requested output path
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
