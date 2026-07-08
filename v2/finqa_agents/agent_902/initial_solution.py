import argparse
import re

def parse_number(value: str) -> int:
    """Utility to extract integer from a cell that might contain commas, currency symbols or spaces."""
    # remove anything that is not a digit
    cleaned = re.sub(r"[^0-9]", "", value)
    return int(cleaned) if cleaned else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where answer will be stored")
    args = parser.parse_args()

    # Table extracted from the scenario. In a real data-extraction pipeline these values would
    # be parsed automatically, here we recreate the minimal subset that is relevant for the question.
    table = [
        {
            "plan_category": "equity compensation plans approved by security holders",
            "shares_to_be_issued": "34317386",  # column (a)
            "weighted_average_exercise_price": "$ 16.11",  # column (b) – not needed here
            "securities_remaining": "52359299"  # column (c)
        }
    ]

    # Locate the row we need
    target_row = next(row for row in table if row["plan_category"].startswith("equity compensation plans approved by security holders"))

    # The question asks for the *total number* of equity compensation plans approved by security holders.
    # From the context of the 10-K footnotes, this total is the sum of:
    #   (a) shares of common stock to be issued upon exercise of outstanding options, warrants and rights
    #   (c) securities remaining available for future issuance under equity compensation plans
    shares_to_be_issued = parse_number(target_row["shares_to_be_issued"])
    securities_remaining = parse_number(target_row["securities_remaining"])

    total_number = shares_to_be_issued + securities_remaining

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_number))


if __name__ == "__main__":
    main()
