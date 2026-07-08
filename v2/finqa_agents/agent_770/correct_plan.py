import argparse

# Import tools constructed in step 3
from tools import fetch_metric_value, compute_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ---------------- Correct plan execution -----------------
    # 1. Retrieve the numeric value for Total Operating Expenses in 2016
    value_2016 = fetch_metric_value("total operating expenses", 2016)
    if value_2016 is None:
        raise RuntimeError("Could not retrieve Total Operating Expenses for 2016 from DB")

    # 2. Retrieve the numeric value for Total Operating Expenses in 2018
    value_2018 = fetch_metric_value("total operating expenses", 2018)
    if value_2018 is None:
        raise RuntimeError("Could not retrieve Total Operating Expenses for 2018 from DB")

    # 3. Compute percentage change from 2016 to 2018 (new – old / old * 100)
    pct_change = compute_percentage_change(old_value=value_2016, new_value=value_2018, round_to_int=True)

    # 4. Format as required answer string (e.g., "-55%")
    answer = f"{int(pct_change)}%"

    # 5. Persist answer to the requested output file
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()