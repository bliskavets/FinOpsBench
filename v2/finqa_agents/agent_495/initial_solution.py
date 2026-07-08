import argparse
import re

scenario = """
humana inc .
notes to consolidated financial statements 2014 ( continued ) 15 .
stockholders 2019 equity as discussed in note 2 , we elected to early adopt new guidance related to accounting for employee share-based payments prospectively effective january 1 , 2016 .
...
on october 26 , 2016 , the board declared a cash dividend of $ 0.29 per share that was paid on january 27 , 2017 to stockholders of record on january 12 , 2017 , for an aggregate amount of $ 43 million .
..."""


def extract_number(pattern: str, text: str) -> float:
    """Helper to extract the first floating number that follows a given regex pattern"""
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found in text")
    # Group(1) should capture the numeric value (with optional commas, dollar sign already removed in pattern)
    num_str = match.group(1).replace(',', '')
    return float(num_str)


def compute_stockholders(text: str) -> int:
    # Remove newlines to make regex across sentences easier
    compressed = re.sub(r"\s+", " ", text)

    # Extract per-share dividend mentioned before "per share"
    per_share_pattern = r"\$\s*([0-9]*\.?[0-9]+)\s*per share"
    per_share = extract_number(per_share_pattern, compressed)

    # Extract aggregate amount mentioned before "million" but after "$" sign
    aggregate_pattern = r"\$\s*([0-9]*\.?[0-9]+)\s*million"
    aggregate_millions = extract_number(aggregate_pattern, compressed)

    total_amount = aggregate_millions * 1_000_000  # convert to dollars, although we only need ratio

    # Compute number of shares (in units) and then scale to millions for readability
    shares = total_amount / per_share  # number of shares
    shares_millions = shares / 1_000_000

    # The narrative answer in filings usually rounds to the nearest million shares
    return int(round(shares_millions))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file path')
    args = parser.parse_args()

    answer = str(compute_stockholders(scenario))

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
