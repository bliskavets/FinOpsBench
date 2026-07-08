import argparse
from typing import List

# Import augmented tools
from tools_augmented import (
    list_all_segments,
    get_expense_for_segment,
    sum_numbers,
    calculate_percentage_decrease,
)

def total_severance_for_year(year: int) -> float:
    """Aggregate severance & other benefits across *all* segments for the
    given fiscal `year` using only the high-level tools provided.
    The path is deliberately multi-hop:
        1. Fetch segment names.
        2. For each segment query the severance amount for the year.
        3. Sum the list via the dedicated arithmetic helper.
    """
    segments: List[str] = list_all_segments()             # Tool 1
    per_segment_values: List[float] = [
        get_expense_for_segment(year, seg, "Severance and Other Benefits")  # Tool 2 (called N times)
        for seg in segments
    ]
    year_total: float = sum_numbers(per_segment_values)   # Tool 3
    return year_total

def main(output_path: str):
    # Step A – derive the totals for 2015 and 2016 via multiple tool hops
    total_2015 = total_severance_for_year(2015)
    total_2016 = total_severance_for_year(2016)

    # Step B – compute the percentage decrease using the math helper
    pct_decrease = calculate_percentage_decrease(total_2015, total_2016)  # Tool 4

    # Step C – format & persist
    answer = f"{pct_decrease}%"
    with open(output_path, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan (augmented) – compute severance expense decrease 2015→2016")
    parser.add_argument("--output", required=True, help="File path where the final answer will be written")
    args = parser.parse_args()
    main(args.output)