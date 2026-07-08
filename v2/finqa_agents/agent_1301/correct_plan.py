import argparse
from tools import get_shareholder_return, compute_roi_percentage


def main(output_path: str):
    # Step 1: fetch the initial and final cumulative return figures
    start_val = get_shareholder_return("state street corporation", 2007)
    end_val = get_shareholder_return("state street corporation", 2009)

    # Step 2: compute ROI percentage between the two points
    roi_pct = compute_roi_percentage(start_val, end_val)

    # Step 3: round to one decimal place and format with a percent sign
    formatted_answer = f"{round(roi_pct, 1)}%"

    # Step 4: write out the answer
    with open(output_path, "w") as f:
        f.write(formatted_answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ROI for State Street Corp (2007-2009)")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()
    main(args.output)
