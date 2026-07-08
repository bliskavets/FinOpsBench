import argparse
from tools import get_cumulative_return, convert_cumulative_to_total_return, pretty_format_number


def main():
    parser = argparse.ArgumentParser(description="Compute the 2012 total return for the S&P 500 group.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # Step 1 – Pull the cumulative index value from the DB via dedicated abstraction.
    cumulative_2012 = get_cumulative_return("s&p 500", 2012)

    # Step 2 – Convert the cumulative value (base-100) into a percentage gain.
    total_return_2012 = convert_cumulative_to_total_return(cumulative_2012)

    # Step 3 – Pretty-print the final number so it matches the expected answer format.
    answer_text = pretty_format_number(total_return_2012)

    # Persist the result for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_text)


if __name__ == "__main__":
    main()
