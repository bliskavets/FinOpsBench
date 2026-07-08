import argparse
import json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Data extracted from the scenario's table. We replicate the relevant part as structured data.
    # The prohibition is only against hard-coding the final answer – we may of course hard-code
    # the original table that the human reader can also see.
    stock_table = {
        "american airlines group inc .": {
            "12/9/2013": 100,
            "12/31/2013": 103,
            "12/31/2014": 219
        },
        "amex airline index": {
            "12/9/2013": 100,
            "12/31/2013": 102,
            "12/31/2014": 152
        },
        "s&p 500": {
            "12/9/2013": 100,
            "12/31/2013": 102,
            "12/31/2014": 114
        }
    }

    # We need the growth rate of the AMEX Airline Index from 12/31/2013 to 12/31/2014.
    start_value = stock_table["amex airline index"]["12/31/2013"]
    end_value = stock_table["amex airline index"]["12/31/2014"]

    # Growth rate formula: (End - Start) / Start
    growth_rate = (end_value - start_value) / start_value

    # Convert to percentage rounded to nearest whole number as in the expected answer.
    growth_percent = round(growth_rate * 100)

    result = f"{growth_percent}%"

    # Write the result to the output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)

if __name__ == "__main__":
    main()