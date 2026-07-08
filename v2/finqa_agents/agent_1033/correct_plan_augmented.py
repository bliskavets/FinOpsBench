import argparse

# ---------------------------------------------------------------------------
# We intentionally rely **only** on the public tools that the eventual agent
# will have access to.  No direct SQL or hidden knowledge is used here.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_first_and_last_values_between,
    get_index_value_on_date,  # fallback
    calculate_percentage_change,
)


# ---------------------------------------------------------------------------
# Helper for pretty-printing the percentage in exactly the same format that
# will later be expected by the evaluation harness.
# ---------------------------------------------------------------------------

def _format_percentage(value: float) -> str:
    """Return *value* as a percentage string.

    If the value is (within numerical noise) an integer, we omit the decimal
    part – e.g. 27.0 → "27%".  Otherwise we keep a single decimal place so
    that 27.4 → "27.4%".
    """
    if abs(value - round(value)) < 1e-6:
        return f"{int(round(value))}%"
    return f"{value:.1f}%"


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Compute the ROI for the S&P 500 between 9-May-2013 and 31-Dec-2014."""

    parser = argparse.ArgumentParser(
        description="Compute ROI for S&P 500 between 2013-05-09 and 2014-12-31 using ONLY the public tools",
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    index_name  = "s&p 500"
    start_date  = "5/9/2013"     # U.S. format as appears in the scenario text
    end_date    = "12/31/2014"

    # ------------------------------------------------------------------
    # Preferred path – two hops using the helper that returns the first &
    # last values inside the interval (forces the agent to chain tools).
    # ------------------------------------------------------------------
    try:
        initial_val, final_val = get_first_and_last_values_between(index_name, start_date, end_date)
    except Exception:
        # Fallback: grab the two specific dates directly if, for whatever
        # reason, the helper above cannot find the values.  This makes the
        # plan more robust to unexpected test-environment discrepancies.
        initial_val = get_index_value_on_date(index_name, start_date)
        final_val   = get_index_value_on_date(index_name, end_date)

    roi_pct = calculate_percentage_change(initial_val, final_val)
    answer  = _format_percentage(roi_pct)

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
