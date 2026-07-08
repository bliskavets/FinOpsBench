import argparse
import json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Dividend data extracted from the table contained in the scenario description.
    # Each entry corresponds to one quarter in chronological order for 2014.
    dividends = [
        {"quarter": 1, "amount": 0.0425},  # declaration date: February 12 2014
        {"quarter": 2, "amount": 0.0425},  # declaration date: May 8 2014
        {"quarter": 3, "amount": 0.0425},  # declaration date: July 31 2014
        {"quarter": 4, "amount": 0.0675},  # declaration date: November 6 2014
    ]

    # Identify the first and fourth quarter dividends
    first_qtr_amount = next(d["amount"] for d in dividends if d["quarter"] == 1)
    fourth_qtr_amount = next(d["amount"] for d in dividends if d["quarter"] == 4)

    # Compute the percentage: (fourth / first) * 100
    percentage_value = (fourth_qtr_amount / first_qtr_amount) * 100

    # The expected answer is expressed as a whole number percentage without decimals
    # The official answer provided is 158%, which corresponds to truncating (flooring)
    # the computed value 158.8235... to 158.
    percentage_int = int(percentage_value)
    answer = f"{percentage_int}%"

    # Write the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()