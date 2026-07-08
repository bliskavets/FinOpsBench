import argparse, re, sys

def extract_numbers(scenario_text: str, table_text: str):
    # 1. identifiable intangible assets amount in million
    intangible_pattern = re.compile(r"allocated\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million[^\n]*identifiable intangible assets", re.IGNORECASE)
    intangible_match = intangible_pattern.search(scenario_text)
    if not intangible_match:
        raise ValueError("Could not find identifiable intangible assets amount.")
    intangible_million = float(intangible_match.group(1))
    intangible_amount = intangible_million * 1_000_000  # convert to dollars

    # 2. total purchase price consideration from table (numbers are in thousands according to header)
    total_pattern = re.compile(r"total purchase price consideration\s*\|\s*\$?\s*([0-9,]+)", re.IGNORECASE)
    total_match = total_pattern.search(table_text)
    if not total_match:
        raise ValueError("Could not find total purchase price consideration amount.")
    total_thousands = int(total_match.group(1).replace(',', ''))
    total_amount = total_thousands * 1_000  # convert thousands to dollars

    return intangible_amount, total_amount


def calculate_percentage(intangible_amount: float, total_amount: float) -> int:
    percentage = intangible_amount / total_amount * 100
    # round to nearest integer as in the expected answer
    return round(percentage)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Provided scenario description (excerpt) and the markdown table
    scenario_text = (
        "the company allocated $ 80.0 million of the purchase price to identifiable intangible assets to be amortized over two to seven years .\n"
        "in-process research and development expense related to these acquisitions was $ 4.8 million .\n"
    )

    table_text = (
        "||( in thousands )|\n"
        "|-|-|\n"
        "|cash paid net of cash acquired|$ 180618|\n"
        "|fair value of assumed vested or earned stock awards|4169|\n"
        "|acquisition related costs|8016|\n"
        "|total purchase price consideration|$ 192803|\n"
    )

    intangible_amount, total_amount = extract_numbers(scenario_text, table_text)
    percentage = calculate_percentage(intangible_amount, total_amount)
    answer = f"{percentage}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
