import argparse

from tools_augmented import (
    get_segment_code_by_name,
    get_financial_value,
    calculate_percentage_change,
)


def main(output_path: str):
    """Solve the task using *only* the high-level augmented tools.

    Steps
    -----
    1. Discover the segment code that represents the company-wide totals. We look for
       a segment whose human-readable name contains the word "overall". This returns
       the code "OVR" in the augmented DB.
    2. Using that code, fetch the segment income for fiscal years 2018 and 2017 via
       the indirection of `get_financial_value`.
    3. Compute the percentage increase and format the answer exactly as required.
    """

    # ------------------------------------------------------------------
    # Step 1 – Discover the correct segment code programmatically
    # ------------------------------------------------------------------
    overall_code = get_segment_code_by_name("overall")
    if overall_code is None:
        raise RuntimeError("Could not find the segment code for the overall company totals.")

    # ------------------------------------------------------------------
    # Step 2 – Retrieve the two numeric values that matter
    # ------------------------------------------------------------------
    income_2018 = get_financial_value(2018, "segment income", overall_code)
    income_2017 = get_financial_value(2017, "segment income", overall_code)

    # ------------------------------------------------------------------
    # Step 3 – Calculate the percentage change
    # ------------------------------------------------------------------
    pct_increase = calculate_percentage_change(income_2018, income_2017, decimals=1)

    # ------------------------------------------------------------------
    # Step 4 – Persist the precisely formatted answer
    # ------------------------------------------------------------------
    answer = f"{pct_increase}%"
    with open(output_path, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented DB) – percentage increase in segment income from 2017 to 2018",
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()
    main(args.output)