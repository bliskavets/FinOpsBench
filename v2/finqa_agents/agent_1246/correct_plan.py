import argparse

from tools import fetch_debt_summary, extract_total_debt, compute_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Retrieve debt summaries for the two years of interest
    debt_rows_2015 = fetch_debt_summary(2015)
    debt_rows_2014 = fetch_debt_summary(2014)

    # Step 2: Isolate the total-debt figures
    total_2015 = extract_total_debt(debt_rows_2015)
    total_2014 = extract_total_debt(debt_rows_2014)

    # Step 3: Compute percentage change year-over-year
    pct_change = compute_percentage_change(total_2015, total_2014)

    # Step 4: Round to one decimal place and format as a percentage string
    formatted_answer = f"{round(pct_change, 1)}%"

    # Step 5: Persist the answer
    with open(args.output, "w") as f:
        f.write(formatted_answer)


if __name__ == "__main__":
    main()
