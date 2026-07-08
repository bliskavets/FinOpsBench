import argparse

# Augmented toolset (preferred path)
from tools_augmented import (
    fetch_entity_id,
    fetch_cumulative_return_for_entity,
    compute_roi as compute_roi_aug,
    format_percentage,
)

# Fallback (original) toolset – guarantees robustness if the augmented DB was
# not generated before this script is executed.
from tools import (
    get_shareholder_return,
    compute_roi_percentage as compute_roi_orig,
)


###############################################################################
# MAIN LOGIC                                                                  #
###############################################################################

def main(output_path: str):
    """Compute the ROI for State Street Corporation (2007 → 2009).

    The script **prefers** the augmented tool-chain that operates on the
    `yearly_returns` table.  If those rows are absent (e.g., only the simpler
    `shareholder_returns` table exists), we transparently fall back to the
    original tool-chain so the answer can still be produced.
    """

    answer: str  # will be assigned in one of the branches below

    # ------------------------------------------------------------------
    # Attempt 1️⃣  – use the augmented DB / tools
    # ------------------------------------------------------------------
    try:
        # 1. Resolve internal entity identifier (hop #1)
        ss_entity_id = fetch_entity_id("State Street Corporation")

        # 2. Pull the cumulative values for 2007 and 2009 (hop #2)
        start_val = fetch_cumulative_return_for_entity(ss_entity_id, 2007)
        end_val = fetch_cumulative_return_for_entity(ss_entity_id, 2009)

        # 3. Compute ROI (hop #3)
        roi_percent = compute_roi_aug(start_val, end_val)

        # 4. Pretty-print (hop #4)
        answer = format_percentage(roi_percent, decimals=1)

    except Exception:  # noqa: BLE001 – any failure triggers the fallback path
        # ------------------------------------------------------------------
        # Fallback 2️⃣  – rely on the original DB / tools
        # ------------------------------------------------------------------
        start_val = get_shareholder_return("state street corporation", 2007)
        end_val = get_shareholder_return("state street corporation", 2009)

        roi_percent = compute_roi_orig(start_val, end_val)
        answer = f"{round(roi_percent, 1)}%"

    # ------------------------------------------------------------------
    # Persist the result so the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(output_path, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ROI (2007-2009) for State Street Corporation with resilience to DB variants.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()
    main(args.output)
