import argparse

# Import the public tools exposed for the agent.
from tools import (
    get_cumulative_value,
    compute_percentage_change,
    format_as_percentage,
)


# ---------------------------------------------------------------------------
# CORRECT PLAN (non-agentic, deterministic)
# ---------------------------------------------------------------------------
# Goal: "What is the ROI of an investment in Teleflex Incorporated from 2013
#        to 2014?"
#
# Step-by-step plan using only the approved tools:
#   1. Fetch the cumulative value for Teleflex in 2013.
#   2. Fetch the cumulative value for Teleflex in 2014.
#   3. Compute the percent change between the two years (this is the ROI).
#   4. Format the percentage into a human-readable string (e.g., "24%").
#   5. Write the answer to the file provided via --output.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute Teleflex ROI 2013-2014 using tools.")
    parser.add_argument("--output", required=True, help="Path to the output text file.")
    args = parser.parse_args()

    company = "Teleflex Incorporated"
    start_year, end_year = 2013, 2014

    # 1 & 2. Retrieve the cumulative performance values via the database-backed tool.
    start_val = get_cumulative_value(company, start_year)
    end_val = get_cumulative_value(company, end_year)

    if start_val is None or end_val is None:
        raise RuntimeError("Required data missing from synthetic database. Did you run the generator?")

    # 3. Compute ROI (% change).
    roi = compute_percentage_change(start_val, end_val)

    # 4. Format as percentage string without decimals (per expected answer format).
    answer = format_as_percentage(roi, decimals=0)

    # 5. Persist result.
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()