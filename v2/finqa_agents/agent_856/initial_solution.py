import argparse


def compute_portion():
    """Compute portion of net revenue change due to retail electric price.
    Data is taken from the provided table in the scenario description.
    All amounts are in millions.
    """
    # Values taken directly from the table
    table_values = {
        "2015 net revenue": 5829,
        "2016 net revenue": 6179,
        "retail electric price": 289,
    }

    net_change = table_values["2016 net revenue"] - table_values["2015 net revenue"]
    if net_change == 0:
        raise ValueError("Net change is zero, cannot compute proportion.")

    portion = table_values["retail electric price"] / net_change * 100  # percentage

    # Round to one decimal place to match the required format (82.6%)
    return f"{portion:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute answer for synthetic environment question.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_portion()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
