import argparse
import re
import statistics

SCENARIO_DESCRIPTION = """
information about stock options at december 31 , 2007 follows: .

(omitted table for brevity)

( a ) the weighted-average remaining contractual life was approximately 4.2 years .
at december 31 , 2007 , there were approximately 13788000 options in total that were vested and are expected to vest .
...
 at december 31 , 2006 and 2005 options for 10743000 and 13582000 shares of common stock , respectively , were exercisable at a weighted-average price of $ 58.38 and $ 56.58 , respectively .
 the total intrinsic value of options exercised during 2007 , 2006 and 2005 was $ 52 million , $ 111 million and $ 31 million , respectively .
 at december 31 , 2007 the aggregate intrinsic value of all options outstanding and exercisable was $ 94 million and $ 87 million , respectively .
 ...
"""


def extract_weighted_avg_prices(text: str):
    """Extracts all monetary values that follow a dollar sign in the text and returns them as floats."""
    # We only need the two weighted-average prices that appear together in the sentence for 2006 and 2005.
    # The regex below captures patterns like "$ 58.38" or "$58.38".
    pattern = re.compile(r"\$\s*(\d+\.\d+)")
    prices = [float(match) for match in pattern.findall(text)]
    # From inspection of the scenario, the two numbers we care about are 58.38 and 56.58.
    # To make the logic robust, we'll deduplicate while preserving order, then select 58.38 and 56.58
    seen = set()
    unique_prices = []
    for p in prices:
        if p not in seen:
            unique_prices.append(p)
            seen.add(p)
    # Now, find the prices that correspond to the sentence containing both 58.38 and 56.58 by
    # locating the sentence and extracting its monetary figures again (safer than positional index).
    sentence_pattern = re.compile(r"at december 31 , 2006 and 2005[\s\S]*?weighted-average price of[\s\S]*?\$\s*(\d+\.\d+)[\s\S]*?\$\s*(\d+\.\d+)", re.IGNORECASE)
    match = sentence_pattern.search(text)
    if match:
        first_price, second_price = map(float, match.groups())
        return [first_price, second_price]
    # Fallback in case the above fails – we look for the two closest prices (56–59 range).
    fallback = [p for p in unique_prices if 55 <= p <= 60]
    if len(fallback) >= 2:
        return fallback[:2]
    raise ValueError("Could not locate the required weighted-average prices for 2006 and 2005.")


def compute_average(prices):
    return statistics.mean(prices)


def main():
    parser = argparse.ArgumentParser(description="Compute the average weighted-average exercise price for 2006 and 2005 options outstanding.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    prices_2006_2005 = extract_weighted_avg_prices(SCENARIO_DESCRIPTION)
    average_price = compute_average(prices_2006_2005)

    # Format to two decimal places as in the expected answer
    answer = f"{average_price:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
