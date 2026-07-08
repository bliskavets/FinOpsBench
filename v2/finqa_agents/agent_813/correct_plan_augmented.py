import argparse
from pathlib import Path
from tools_augmented import (
    list_years_for_segment,
    list_components,
    get_component_square_footage,
    compute_company_total_for_year,
)

# ---------------------------------------------------------------------------
# correct_plan_augmented.py – Deterministic reference implementation.
# ---------------------------------------------------------------------------
# The script purposefully walks through **several** tools so that the solution
# involves more than one hop:
#   1) `list_years_for_segment`   – to discover that the requested year (2013)
#                                   exists for the chosen business segment.
#   2) `list_components`          – supplies the canonical set of sub-components
#                                   (owned / leased / gov_owned).
#   3) `get_component_square_footage` (×3) – fetch each component individually
#                                   and compute the segment-level total.
#   4) `compute_company_total_for_year` – obtain the company-wide aggregate
#                                   against which the percentage is measured.
# No single helper directly yields the final answer, ensuring a multi-hop path.
# ---------------------------------------------------------------------------

SEGMENT_NAME = "Missiles and Fire Control"
TARGET_YEAR = 2013


def main(output_path: Path):
    # ------------------------------------------------------------------
    # 1. Sanity-check that 2013 data exists for the segment.
    # ------------------------------------------------------------------
    available_years = list_years_for_segment(SEGMENT_NAME)
    if TARGET_YEAR not in available_years:
        raise RuntimeError(
            f"Year {TARGET_YEAR} data missing for segment '{SEGMENT_NAME}'."
        )

    # ------------------------------------------------------------------
    # 2. Aggregate the three sub-components to get the segment total.
    # ------------------------------------------------------------------
    segment_total = 0.0
    for component in list_components():  # ['owned', 'leased', 'gov_owned']
        val = get_component_square_footage(SEGMENT_NAME, TARGET_YEAR, component)
        segment_total += val

    # ------------------------------------------------------------------
    # 3. Fetch the company-wide total for 2013.
    # ------------------------------------------------------------------
    company_total = compute_company_total_for_year(TARGET_YEAR)
    if company_total == 0:
        raise ZeroDivisionError("Company-wide total is zero – cannot divide.")

    # ------------------------------------------------------------------
    # 4. Compute percentage (nearest integer) and format.
    # ------------------------------------------------------------------
    pct = round(segment_total / company_total * 100)
    answer = f"{pct}%"  # expected "14%"

    # ------------------------------------------------------------------
    # 5. Persist answer to provided path.
    # ------------------------------------------------------------------
    output_path = Path(output_path)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the correct answer using augmented tools."
    )
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    main(args.output)