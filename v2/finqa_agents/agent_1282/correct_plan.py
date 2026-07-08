import argparse
from pathlib import Path

from tools import (
    get_cumulative_total_return,
    compute_roi,
    format_percentage,
)


def solve_question() -> str:
    """Follow the multi-hop reasoning chain, using the exposed tools, to
    answer the question:

        What is the ROI of an investment in the O'Reilly Automotive Inc. from
        2010 to 2011?

    Steps
    -----
    1. Fetch the cumulative total return value for the company on the start
       date (12-31-2010).
    2. Fetch the cumulative total return value for the same company on the end
       date (12-31-2011).
    3. Compute the ROI using the dedicated helper.
    4. Format the numeric ROI as a percentage string rounded to the nearest
       whole number.
    """
    company = "o'reilly automotive inc ."
    start_date = "december 31 , 2010"
    end_date = "december 31 , 2011"

    # 1. & 2. Retrieve the two values from the database via the abstraction
    start_value = get_cumulative_total_return(company, start_date)
    end_value = get_cumulative_total_return(company, end_date)

    if start_value is None or end_value is None:
        raise ValueError("Missing data in the synthetic database – cannot compute answer.")

    # 3. Compute ROI
    roi_raw = compute_roi(start_value, end_value)

    # 4. Format
    answer = format_percentage(roi_raw)
    return answer


def main(output_path: str):
    answer = solve_question()
    # Make sure the output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the ROI for O'Reilly Automotive Inc. (2010→2011)")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
