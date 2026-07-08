import argparse
import json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Recreate the table information from the scenario
    # Each entry corresponds to the total return (assuming $100 invested on 12/31/2012)
    # for the given date.
    peer_group_returns = {
        "12/31/2012": 100,
        "12/31/2013": 137,
        "12/31/2014": 175,
        "12/31/2015": 186,
        "12/31/2016": 188,
        "12/31/2017": 238,
    }

    # "second year of the investment" is the change between the end of the 1st year and
    # the end of the 2nd year, i.e. 12/31/2013 -> 12/31/2014.
    start_value = peer_group_returns["12/31/2013"]
    end_value = peer_group_returns["12/31/2014"]

    increase_pct = (end_value - start_value) / start_value * 100

    # Round to two decimals to match the expected answer format, trailing zeros trimmed as in example.
    answer = f"{increase_pct:.2f}%".rstrip("0").rstrip(".") + "%" if not f"{increase_pct:.2f}%".endswith("%") else f"{increase_pct:.2f}%"
    # The above produces "27.73%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
