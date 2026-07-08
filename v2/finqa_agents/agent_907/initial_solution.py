import argparse


def calculate_percentage():
    # Data extracted from the scenario table (in millions)
    table = {
        "long-term debt obligations": {
            "total": 4033,
            "2006": 119,
            "2007": 1222,
            "2008": 200,
            "2009": 2,
            "2010": 529,
            "thereafter": 1961,
        }
    }

    total_debt = table["long-term debt obligations"]["total"]
    debt_2007 = table["long-term debt obligations"]["2007"]

    percent_2007 = (debt_2007 / total_debt) * 100

    # Round to one decimal place as shown in the expected answer.
    return f"{percent_2007:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the percent of long-term debt obligations due in 2007.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    result = calculate_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    main()
