import argparse
import re

def extract_numbers(text: str):
    # Extract per share amount after "$" and before "per share"
    per_share_match = re.search(r'\$\s*([0-9]+(?:\.[0-9]+)?)\s*per\s+share', text, re.IGNORECASE)
    if not per_share_match:
        raise ValueError('Per-share amount not found')
    per_share = float(per_share_match.group(1))

    # Extract aggregate amount "aggregate amount of $ 68 million"
    aggregate_match = re.search(r'aggregate\s+amount\s+of\s+\$\s*([0-9]+(?:\.[0-9]+)?)\s+million', text, re.IGNORECASE)
    if not aggregate_match:
        raise ValueError('Aggregate amount not found')
    aggregate = float(aggregate_match.group(1))
    return per_share, aggregate


def compute_shares(per_share: float, aggregate: float) -> float:
    # aggregate is in millions already, so shares will be in millions
    return aggregate / per_share


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer to')
    args = parser.parse_args()

    # Scenario description (excerpt that contains relevant sentence)
    scenario = (
        "on november 2 , 2018 , the board declared a cash dividend of $ 0.50 per share "
        "that was paid on january 25 , 2019 to stockholders of record on december 31 , 2018 , "
        "for an aggregate amount of $ 68 million ."
    )

    per_share, aggregate = extract_numbers(scenario)
    shares_millions = compute_shares(per_share, aggregate)

    # As the question asks for amount of shares in millions and numbers are clean, convert to int if whole number
    if shares_millions.is_integer():
        answer = str(int(shares_millions))
    else:
        answer = str(shares_millions)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()