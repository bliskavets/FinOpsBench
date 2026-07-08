import argparse
from pathlib import Path

# -----------------------------------------------------------------------------
# correct_plan.py  –  Deterministic solution that relies exclusively on the
# tools exposed in tools.py (no direct DB access, no hard-coded answer).
# -----------------------------------------------------------------------------
# The reasoning path deliberately uses *two* different tools so that multiple
# hops are required:
#   1) `compute_sum_of_subcomponents` – obtains the owned / leased / gov_owned
#      figures for the requested business segment and returns their arithmetic
#      sum.  This value equals the pre-stored `total`, but forces the agent (or
#      in this case, the scripted plan) to do one intermediate step.
#   2) `get_overall_company_floor_space_total` – fetches the company-wide total
#      against which the segment value is compared.
# The final percentage is then rounded to the nearest whole number and
# formatted as a string with the `%` sign, matching the style expected by the
# evaluation harness.
# -----------------------------------------------------------------------------

from tools import (
    compute_sum_of_subcomponents,
    get_overall_company_floor_space_total,
)


SEGMENT_NAME = "Missiles and Fire Control"


def main(output_path: Path):
    # ------------------------------------------------------------------
    # 1. Fetch the *sum* of sub-components for the requested segment.
    # ------------------------------------------------------------------
    segment_breakdown = compute_sum_of_subcomponents(SEGMENT_NAME)
    segment_total = segment_breakdown["sum"]  # float

    # ------------------------------------------------------------------
    # 2. Fetch the overall company floor-space total.
    # ------------------------------------------------------------------
    company_total = get_overall_company_floor_space_total()

    if company_total == 0:
        raise ZeroDivisionError("Overall company total is zero – cannot divide.")

    # ------------------------------------------------------------------
    # 3. Compute the percentage and format the answer.
    # ------------------------------------------------------------------
    pct = round(segment_total / company_total * 100)
    answer = f"{pct}%"  # expected: "14%"

    # ------------------------------------------------------------------
    # 4. Persist answer to the path provided by the testing harness.
    # ------------------------------------------------------------------
    output_path = Path(output_path)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute correct answer for the scenario.")
    parser.add_argument("--output", required=True, type=Path, help="Where to write the final answer.")
    args = parser.parse_args()
    main(args.output)
