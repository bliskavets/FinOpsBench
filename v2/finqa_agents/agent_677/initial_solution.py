import argparse, re, textwrap, json, sys

def extract_numbers(text):
    # Extract dividend per share (e.g., "$ 0.29 per share")
    per_share_match = re.search(r"\$\s*([\d\.]+)\s*per share", text, re.IGNORECASE)
    if not per_share_match:
        raise ValueError("Dividend per share not found in text")
    dividend_per_share = float(per_share_match.group(1))

    # Extract aggregate amount in millions (e.g., "aggregate amount of $ 43 million")
    aggregate_match = re.search(r"aggregate amount of\s*\$\s*([\d\.]+)\s*million", text, re.IGNORECASE)
    if not aggregate_match:
        raise ValueError("Aggregate amount not found in text")
    aggregate_millions = float(aggregate_match.group(1))

    return dividend_per_share, aggregate_millions


def compute_stockholders(dividend_per_share, aggregate_millions):
    # Number of shares (in millions) = aggregate cash (millions) / dividend per share
    shares_in_millions = aggregate_millions / dividend_per_share
    # The report generally rounds to the nearest whole million
    return int(round(shares_in_millions))


def main():
    parser = argparse.ArgumentParser(description="Initial solution for the synthetic environment task")
    parser.add_argument("--output", required=True, help="Output file to write the answer")
    args = parser.parse_args()

    # Scenario description (the agent will receive it later, but we embed it here for deterministic execution)
    scenario_text = textwrap.dedent(
        """
        declaration and payment of future quarterly dividends is at the discretion of our board and may be adjusted as business needs or market conditions change .
        in addition , under the terms of the merger agreement , we have agreed with aetna to coordinate the declaration and payment of dividends so that our stockholders do not fail to receive a quarterly dividend around the time of the closing of the merger .
        on october 29 , 2015 , the board declared a cash dividend of $ 0.29 per share that was paid on january 29 , 2016 to stockholders of record on december 30 , 2015 , for an aggregate amount of $ 43 million .
        stock total return performance the following graph compares our total return to stockholders with the returns of the standard & poor 2019s composite 500 index ( 201cs&p 500 201d ) and the dow jones us select health care providers index ( 201cpeer group 201d ) for the five years ended december 31 , 2015 .
        the graph assumes an investment of $ 100 in each of our common stock , the s&p 500 , and the peer group on december 31 , 2010 , and that dividends were reinvested when paid. .
        """
    ).strip()

    # Extract relevant numbers
    dividend_per_share, aggregate_millions = extract_numbers(scenario_text)

    # Compute answer
    answer_millions = compute_stockholders(dividend_per_share, aggregate_millions)

    # Write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_millions))


if __name__ == "__main__":
    main()
