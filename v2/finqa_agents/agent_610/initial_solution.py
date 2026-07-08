import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Hard-coded table data extracted from the scenario description
    cumulative_returns = {
        "jpmorgan chase": {
            "2012": 100.00,
            "2013": 136.71,
            "2014": 150.22,
            "2015": 162.79,
            "2016": 219.06,
            "2017": 277.62,
        },
        "s&p 500 index": {
            "2012": 100.00,
            "2013": 132.37,
            "2014": 150.48,
            "2015": 152.55,
            "2016": 170.78,
            "2017": 208.05,
        },
    }

    # We compare the cumulative value at the end of 2017
    jpm_2017 = cumulative_returns["jpmorgan chase"]["2017"]
    sp500_2017 = cumulative_returns["s&p 500 index"]["2017"]

    answer = "yes" if jpm_2017 > sp500_2017 else "no"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()