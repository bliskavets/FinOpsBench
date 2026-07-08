import argparse

def compute_percentage_change(old, new):
    """Compute rounded percentage change from old to new value."""
    change = (new - old) / old * 100
    # round to nearest integer
    rounded_change = int(round(change))
    return rounded_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    # Data extracted from the provided table in the scenario description
    # year : average spot rate (R$ / MWh)
    average_spot_rate = {
        2014: 689,
        2015: 287,
        2016: 94,
        # 2017 is intentionally left out because it is not provided in the table
    }

    # We need the percentage change between 2015 and 2016
    rate_2015 = average_spot_rate[2015]
    rate_2016 = average_spot_rate[2016]

    pct_change = compute_percentage_change(rate_2015, rate_2016)

    answer = f"{pct_change}%"

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()