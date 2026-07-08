import re
import argparse

SCENARIO_TEXT = """
entergy arkansas 2019s intent to implement a forward test year formula rate plan pursuant to arkansas legislation passed in 2015 , and requested a retail rate increase of $ 268.4 million , with a net increase in revenue of $ 167 million .
"""


def extract_millions(pattern: str, text: str) -> float:
    """Helper to extract the first floating number (in millions) that follows the pattern."""
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found in text")
    return float(match.group(1))


def calculate_ratio(text: str) -> float:
    requested_pattern = r"requested a retail rate increase of \$\s*([\d\.]+)\s*million"
    net_pattern = r"net increase in revenue of \$\s*([\d\.]+)\s*million"

    requested = extract_millions(requested_pattern, text)
    net_inc = extract_millions(net_pattern, text)

    if net_inc == 0:
        raise ZeroDivisionError("Net increase is zero; cannot divide")
    return round(requested / net_inc, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    ratio = calculate_ratio(SCENARIO_TEXT)

    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()