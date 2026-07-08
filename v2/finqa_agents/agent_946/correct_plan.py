import argparse
from tools import fetch_company_performance, compute_percentage_change


def main(output_path: str):
    # Step 1: fetch start and end cumulative-return values for Apple Inc.
    company = "apple inc ."  # store name exactly as in DB
    start_label = "september2013"
    end_label = "september2018"

    start_val = fetch_company_performance(company, start_label)
    if start_val is None:
        raise ValueError("Could not retrieve starting value for Apple Inc. on September 2013")

    end_val = fetch_company_performance(company, end_label)
    if end_val is None:
        raise ValueError("Could not retrieve ending value for Apple Inc. on September 2018")

    # Step 2: calculate cumulative percentage return over the five-year horizon
    pct_return = compute_percentage_change(start_val, end_val)

    # Step 3: format as an integer percentage followed by the % sign
    answer = f"{int(round(pct_return))}%"

    # Output the answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required answer using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()
    main(args.output)
