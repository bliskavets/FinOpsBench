import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where answer will be written")
    args = parser.parse_args()

    # Data extracted from the scenario table (all figures are index values assuming $100 invested)
    # The structure is: entity -> {year: value}
    performance_data = {
        "teleflex incorporated": {
            2012: 100,
            2013: 134,
            2014: 166,
            2015: 192,
            2016: 237,
            2017: 368,
        }
    }

    start_year = 2012
    end_year = 2017
    company = "teleflex incorporated"

    start_value = performance_data[company][start_year]
    end_value = performance_data[company][end_year]

    roi_percentage = (end_value - start_value) / start_value * 100

    # Format without unnecessary decimals, e.g., 268.0% -> 268%
    if roi_percentage.is_integer():
        roi_str = f"{int(roi_percentage)}%"
    else:
        roi_str = f"{roi_percentage:.2f}%".rstrip('0').rstrip('.') + "%"

    with open(args.output, "w") as f:
        f.write(roi_str)


if __name__ == "__main__":
    main()