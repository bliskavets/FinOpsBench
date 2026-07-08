import argparse
from typing import Optional

# Import augmented tools
from tools_augmented import (
    list_acquisitions_by_year_range,
    get_acquired_technology_amount,
    get_total_consideration,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Helper encapsulating the multi-hop reasoning path that an agent is expected
# to discover when working with the *augmented* tool set.
# ---------------------------------------------------------------------------

def compute_percentage_acquired_tech() -> Optional[str]:
    """Return the percentage string representing the share of the purchase
    price spent on *acquired technology* for the acquisition that exposes both
    the "acquired technology" and the "total consideration" components.

    The function searches across many acquisitions (1990-2020 for safety) and
    stops at the first one that contains both required figures.  If none are
    found, *None* is returned (should never happen given our dataset).
    """

    # 1️⃣  Discovery step: fetch *all* acquisition names within a broad year
    # window so we do not need to know the exact name upfront.
    candidate_names = list_acquisitions_by_year_range(1990, 2020)

    # 2️⃣  Iterate until we find an acquisition that has the two numeric values
    # we need.
    for acq_name in candidate_names:
        tech_amt = get_acquired_technology_amount(acq_name)
        total_amt = get_total_consideration(acq_name)

        if tech_amt is None or total_amt is None:
            # This acquisition does not expose the right combination of data;
            # move to the next one.
            continue

        # 3️⃣  Use the dedicated helper to compute a properly-formatted
        # percentage (one decimal place, as per the original answer).
        return calculate_percentage(tech_amt, total_amt, decimals=1)

    # Should not reach here with the provided dataset.
    return None


# ---------------------------------------------------------------------------
# CLI entry-point (mirrors the contract used by the evaluation harness)
# ---------------------------------------------------------------------------

def main() -> str:
    pct = compute_percentage_acquired_tech()
    if pct is None:
        raise RuntimeError("Unable to compute the requested percentage from the DB.")
    return pct


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ground-truth answer using augmented toolset")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w") as f_out:
        f_out.write(answer)
