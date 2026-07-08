import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Hard-coded snapshot of the relevant data extracted from the narrative table.
    # Values are expressed in millions of dollars for consistency with the source.
    goodwill_data_2012 = {
        "retail_brokerage": 1791.8,
        "market_making": 142.4,
        "total_goodwill": 1934.2,
    }

    market_making = goodwill_data_2012["market_making"]
    total_goodwill = goodwill_data_2012["total_goodwill"]

    # Compute percentage allocation (market_making / total) * 100
    percentage = (market_making / total_goodwill) * 100

    # The expected answer format from the sample is an integer percentage with a percent sign.
    # We therefore round to the nearest whole number.
    answer = f"{round(percentage)}%"

    # Write the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()