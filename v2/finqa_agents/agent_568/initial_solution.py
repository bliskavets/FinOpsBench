import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Data taken from the provided table in the scenario description
    table = {
        "disca": {
            "2008-09-18": 100.00,
            "2008-09-30": 103.19,
            "2008-12-31": 102.53,
        },
        "discb": {
            "2008-09-18": 100.00,
            "2008-09-30": 105.54,
            "2008-12-31": 78.53,
        },
        "disck": {
            "2008-09-18": 100.00,
            "2008-09-30": 88.50,
            "2008-12-31": 83.69,
        },
        "s&p 500": {
            "2008-09-18": 100.00,
            "2008-09-30": 96.54,
            "2008-12-31": 74.86,
        },
        "peer group": {
            "2008-09-18": 100.00,
            "2008-09-30": 92.67,
            "2008-12-31": 68.79,
        },
    }

    # We are asked for the cumulative total shareholder return on DISCB
    start_value = table["discb"]["2008-09-18"]
    end_value = table["discb"]["2008-12-31"]

    cumulative_return_pct = (end_value - start_value) / start_value * 100
    # Round to two decimals to match expected presentation
    cumulative_return_pct = round(cumulative_return_pct, 2)

    # Convert to string with sign preserved
    answer = f"{cumulative_return_pct:.2f}" if cumulative_return_pct >= 0 else f"{cumulative_return_pct:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
