import argparse
from typing import List

from tools_augmented import (
    list_available_fiscal_years,
    list_versions_for_year,
    list_reference_points,
    get_aro_amount,
    compute_percentage_change,
)

###############################################################################
# Correct plan for the *augmented* environment (non-agentic, deterministic)
###############################################################################

def pick_audited_version(year: int) -> str:
    """Return the canonical *audited* version string for the given *year*.

    The augmented DB may contain several versions of the same metric
    (e.g. ``'audited'``, ``'prelim'``).  We deliberately *discover* the
    available versions first and then choose the one that equals
    ``'audited'`` (case-insensitive) because this is what financial
    analysts would typically rely on.
    """
    versions: List[str] = list_versions_for_year(year)
    for v in versions:
        if v.lower() == "audited":
            return v  # keep original capitalisation as stored in DB
    raise ValueError(f"No audited data available for fiscal year {year} – cannot continue.")


def main(out_path: str) -> None:
    """Compute the percentage decrease in Asset-Retirement-Obligation (ARO)
    balances from fiscal-year-end 2007 to fiscal-year-end 2008 **using the
    augmented tool-set only**.

    Logical chain (all hops use public tools):
        1. Inspect which fiscal years are in the DB (pure exploration).
        2. For 2008, discover what data *versions* exist.
        3. Pick the canonical ``audited`` version.
        4. Confirm that both reference points (SOY & EOY) are available.
        5. Fetch the numeric amounts – SOY 2008 (= EOY 2007) and EOY 2008.
        6. Compute the percentage change.
        7. Render as a string rounded to a single decimal place with a '%'.
    """

    # (1) – just for completeness; not strictly needed.
    _ = list_available_fiscal_years()

    # (2) + (3)
    version = pick_audited_version(2008)

    # (4) – ensure both reference points are present (defensive programming)
    ref_points = {rp.upper() for rp in list_reference_points(2008, version)}
    required = {"SOY", "EOY"}
    if not required.issubset(ref_points):
        missing = required - ref_points
        raise RuntimeError(f"Missing reference points in DB: {missing}")

    # (5) – pull the balances
    start_val = get_aro_amount(2008, "SOY", version)  # represents 2007 EOY
    end_val   = get_aro_amount(2008, "EOY", version)

    # (6)
    pct_change = compute_percentage_change(start_val, end_val)

    # (7)
    answer = f"{round(pct_change, 1)}%"

    with open(out_path, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute % decrease in ARO from 2007 to 2008 using augmented tools",
    )
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    main(args.output)