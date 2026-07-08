import argparse


def get_table_data():
    """Return the performance table as a list of dictionaries."""
    # Re-create the table contained in the scenario description
    data = [
        {
            "date": "december 31 2012",
            "pmi": 100.0,
            "peer_group": 100.0,
            "sp500": 100.0,
        },
        {
            "date": "december 31 2013",
            "pmi": 108.5,
            "peer_group": 122.8,
            "sp500": 132.4,
        },
        {
            "date": "december 31 2014",
            "pmi": 106.2,
            "peer_group": 132.5,
            "sp500": 150.5,
        },
        {
            "date": "december 31 2015",
            "pmi": 120.4,
            "peer_group": 143.5,
            "sp500": 152.6,
        },
        {
            "date": "december 31 2016",
            "pmi": 130.8,
            "peer_group": 145.6,
            "sp500": 170.8,
        },
        {
            "date": "december 31 2017",
            "pmi": 156.8,
            "peer_group": 172.7,
            "sp500": 208.1,
        },
    ]
    return data


def compute_difference():
    """Compute the difference in percentage cumulative total shareholder return between PMI and S&P 500 for 2017."""
    table = get_table_data()

    # Find the 2017 row
    row_2017 = next(row for row in table if row["date"] == "december 31 2017")

    pmi_2017 = row_2017["pmi"]
    sp500_2017 = row_2017["sp500"]

    # Difference (PMI minus S&P 500)
    diff = pmi_2017 - sp500_2017

    # Round to one decimal place and format as a percentage string
    diff_rounded = round(diff, 1)
    return f"{diff_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_difference()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()