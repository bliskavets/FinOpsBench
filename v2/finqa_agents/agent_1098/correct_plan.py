import argparse
from typing import Optional

# Import the public tools created in step 3
from tools import (
    list_acquisition_names,
    get_acquisition_id,
    get_line_item_amount,
    calculate_percentage,
)


# ---------------------------------------------------------------------------
# Helper that encapsulates the multi-hop reasoning path the agent is expected
# to discover.  We replicate that logic here in a deterministic way so that we
# can compute the ground-truth answer.
# ---------------------------------------------------------------------------

def compute_percentage_for_acquired_technology() -> Optional[str]:
    """Return the percentage string for the acquisition that has both
    'acquired technology' and 'total consideration' figures.  None is returned
    if no such acquisition exists (should not happen in our dataset)."""

    for acq_name in list_acquisition_names():
        acq_id = get_acquisition_id(acq_name)
        if acq_id is None:
            continue  # defensive, should not happen

        # Retrieve the two relevant monetary figures (in millions of dollars)
        acquired_tech_amt = get_line_item_amount(acq_id, "acquired technology")
        total_consideration_amt = get_line_item_amount(acq_id, "total consideration")

        # Only proceed if both values are present and non-null
        if acquired_tech_amt is None or total_consideration_amt is None:
            continue

        # Use the dedicated helper tool to format the percentage nicely
        return calculate_percentage(acquired_tech_amt, total_consideration_amt, decimals=1)

    # If we reach this point, the required information was not found
    return None


# ---------------------------------------------------------------------------
# Entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def main():
    pct_str = compute_percentage_for_acquired_technology()
    if pct_str is None:
        raise RuntimeError("Unable to compute the required percentage.")
    return pct_str


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w") as f_out:
        f_out.write(answer)
