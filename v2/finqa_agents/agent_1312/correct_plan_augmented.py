import argparse
from typing import List

from tools_augmented import (
    list_segment_codes,
    get_segment_full_name,
    list_metric_codes_for_segment,
    get_metric_description,
    list_years_for_segment_metric,
    get_metric_value,
    compute_arithmetic_mean,
    round_to_nearest_int,
)


def _identify_mst_segment_code() -> str:
    """Return the segment-code corresponding to *Mission Systems & Training*.
    The search is performed programmatically so that the logic is robust even
    if the mapping changes in the database.
    """
    for code in list_segment_codes():
        full_name = get_segment_full_name(code) or ""
        if "mission systems" in full_name.lower():
            return code
    raise RuntimeError("Could not locate MST segment in database")


def _identify_operating_profit_metric_code(segment_code: str) -> str:
    """Return the metric-code that represents *Operating profit*."""
    for m_code in list_metric_codes_for_segment(segment_code):
        desc = get_metric_description(m_code) or ""
        if "operating profit" in desc.lower():
            return m_code
    raise RuntimeError("Operating-profit metric not found for segment: " + segment_code)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Locate the correct segment and metric codes via discovery tools.
    # ------------------------------------------------------------------
    mst_code = _identify_mst_segment_code()
    oper_prof_code = _identify_operating_profit_metric_code(mst_code)

    # ------------------------------------------------------------------
    # 2. Identify which fiscal years have data for that metric & segment.
    #    Then focus on 2011–2013.
    # ------------------------------------------------------------------
    years_available: List[int] = list_years_for_segment_metric(mst_code, oper_prof_code)
    target_years = [y for y in years_available if 2011 <= y <= 2013]

    if len(target_years) != 3:
        raise RuntimeError("Missing one or more required fiscal years: 2011-2013")

    # ------------------------------------------------------------------
    # 3. Fetch the numeric values for each year.
    # ------------------------------------------------------------------
    profits: List[float] = []
    for y in target_years:
        val = get_metric_value(mst_code, oper_prof_code, y)
        if val is None:
            raise RuntimeError(f"No operating-profit value for year {y}")
        profits.append(val)

    # ------------------------------------------------------------------
    # 4. Compute the arithmetic mean and round to nearest integer.
    # ------------------------------------------------------------------
    avg_profit = compute_arithmetic_mean(profits)
    answer_int = round_to_nearest_int(avg_profit)

    # ------------------------------------------------------------------
    # 5. Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fout:
        fout.write(str(answer_int))


if __name__ == "__main__":
    main()
