import argparse
from typing import List

# Import augmented tools that an agent will have to rely on.
from tools_augmented import (
    get_metric_value,
    round_to_nearest_million,
    list_capex_segments,
    get_capex_for_segment,
    sum_numbers,
    absolute_value,
    add_numbers,
)


def compute_capex_total(year: int) -> float:
    """Aggregate capital-expenditure cash outflow for *all* segments.

    Steps (all via public tools):
    1. Retrieve list of cap-ex reporting segments for the year.
    2. For each segment, fetch the spending figure (negative number).
    3. Sum the segment numbers to obtain the total cap-ex (still negative).
    """

    segments: List[str] = list_capex_segments(year)
    segment_spend: List[float] = [get_capex_for_segment(year, seg) for seg in segments]
    total_capex_negative: float = sum_numbers(segment_spend)  # still negative
    return total_capex_negative


def compute_answer() -> float:
    """Compute 2007 free cash flow *without* capital spending using the
    augmented toolset.

    – Step A: obtain published free cash flow for 2007 and round it.
    – Step B: aggregate capital-spending cash outflow across segments and take
      its absolute value.
    – Step C: add the two figures to arrive at free cash flow absent cap-ex.
    """

    # Step A – published FCF and rounding
    fcf_raw: float = get_metric_value(2007, "free_cash_flow")
    fcf_rounded: int = round_to_nearest_million(fcf_raw)  # 440

    # Step B – total capital spending (negative) → absolute value
    capex_negative: float = compute_capex_total(2007)      # -308.5
    capex_positive: float = absolute_value(capex_negative) # 308.5

    # Step C – add
    result: float = add_numbers(fcf_rounded, capex_positive)  # 748.5

    # Single decimal place to match expected answer format
    return round(result, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute answer using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    answer_value: float = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer_value))


if __name__ == "__main__":
    main()
