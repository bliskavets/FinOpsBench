import argparse


def main(output_path: str):
    # Manually encode the values that are present in the table from the scenario
    # Keys are the row names and the values are the list of yearly data points
    table = {
        "apple inc.": [100, 163, 250, 335, 589, 431],
        "s&p 500 index": [100, 93, 103, 104, 135, 161],
        "s&p computer hardware index": [100, 118, 140, 159, 255, 197],
        "dow jones us technology supersector index": [100, 111, 124, 128, 166, 175],
    }

    # We are asked about the 6-year period starting 9/30/2008 and ending 9/30/2013.
    # For every series the first element is the initial investment (100) on 9/30/2008
    # and the last element is its value on 9/30/2013.

    # Extract Apple and S&P 500 numbers
    apple_start, apple_end = table["apple inc."][0], table["apple inc."][-1]
    sp500_start, sp500_end = table["s&p 500 index"][0], table["s&p 500 index"][-1]

    # Calculate total return percentages relative to the initial $100 investment
    apple_return_pct = (apple_end - apple_start)  # since start is 100, difference equals % return
    sp500_return_pct = (sp500_end - sp500_start)

    # Outperformance is the difference between the two total return percentages
    outperformance_pct = apple_return_pct - sp500_return_pct

    answer = f"{outperformance_pct}%"  # Produce the answer in the requested format

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute Apple outperformance over the S&P 500 index.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)