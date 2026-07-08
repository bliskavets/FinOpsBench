import argparse, re, json, sys, textwrap

def extract_numbers(text: str):
    """Extract share counts and prices for 2009, 2008, 2007 from the scenario text.
    Returns two lists [shares_2009, shares_2008, shares_2007] and [price_2009, price_2008, price_2007]
    """
    # Regular expression that captures the three share amounts and three prices in the sentence
    pattern = (r"shares of common stock of\s+([\d,]+)\s*,\s*([\d,]+)\s*and\s*([\d,]+)\s*"
               r"were issued under the espp at a weighted-average price of \$\s*([\d.]+)\s*,\s*\$\s*([\d.]+)\s*"
               r"and \$\s*([\d.]+) during 2009 , 2008 and 2007 , respectively")
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        raise ValueError("Unable to locate the relevant sentence in the scenario text.")

    shares = [int(m.replace(',', '')) for m in match.group(1, 2, 3)]
    prices = [float(p) for p in match.group(4, 5, 6)]
    return shares, prices


def compute_total_value(shares, prices):
    # shares and prices are ordered [2009, 2008, 2007]
    return sum(s * p for s, p in zip(shares, prices))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario description (excerpt that contains the needed information).
    scenario_text = textwrap.dedent(
        """
        shares of common stock of 65005 , 36836 and 20759 were issued under the espp at a weighted-average price of $ 12.78 , $ 20.97 and $ 37.25 during 2009 , 2008 and 2007 , respectively .
        """
    )

    shares, prices = extract_numbers(scenario_text)
    total_value = compute_total_value(shares, prices)

    # Format to 2 decimal places as in the reference answer
    answer = f"{total_value:.2f}"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()