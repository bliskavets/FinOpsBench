import argparse

# ---------------------------------------------------------------------------
# We solve the task *only* through the public tools that an agent will also
# have access to.  No direct DB queries or hard-coded numbers are allowed.
# ---------------------------------------------------------------------------
from tools import (
    get_index_value_on_date,
    calculate_roi_percentage,
)


def _format_percentage(value: float) -> str:
    """Pretty-print *value* as a percentage string.

    If the value is (very close to) an integer, omit the decimal part so that
    ``27.0`` becomes ``"27%"`` instead of ``"27.0%"``.  Otherwise keep a single
    decimal place.
    """
    if abs(value - round(value)) < 1e-6:
        return f"{int(round(value))}%"
    return f"{value:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the ROI for the S&P 500 between May-9-2013 and Dec-31-2014 using the public tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    index_name = "s&p 500"

    # The scenario specifies that $100 is invested on 5/9/2013 and the
    # investment is sold on 12/31/2014.
    initial_date = "5/9/2013"      # U.S. M/D/YYYY format is accepted by the tool.
    final_date = "12/31/2014"

    initial_val = get_index_value_on_date(index_name, initial_date)
    final_val = get_index_value_on_date(index_name, final_date)

    roi_pct = calculate_roi_percentage(initial_val, final_val)
    answer = _format_percentage(roi_pct)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()