import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Anticipated benefit payments table extracted from the scenario description
    # Values are in millions
    table = {
        "2011": 7.2,
        "2012": 8.2,
        "2013": 8.6,
        "2014": 9.5,
        "2015": 10.0,
        "2016-2020": 62.8,
    }

    # According to the question, we need the ratio of the anticipated benefit payments
    # for the period 2016-2020 to the payment for the year 2015.
    value_2015 = table["2015"]
    value_2016_2020 = table["2016-2020"]

    ratio = value_2016_2020 / value_2015  # 62.8 / 10.0

    # Format the answer to match the expected representation (two decimal places)
    answer = f"{ratio:.2f}".rstrip("0").rstrip(".") if "." in f"{ratio:.2f}" else f"{ratio:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()