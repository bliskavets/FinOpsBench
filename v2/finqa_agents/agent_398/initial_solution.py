import argparse
import re

def parse_amount(value_str):
    """Convert a string like '$ 293.9' or '-2.5 ( 2.5 )' into float. Only the first numeric token is used."""
    # Remove $ and commas and parentheses
    cleaned = value_str.replace('$', '').replace(',', '')
    # Extract first floating number (could have negative sign)
    match = re.search(r'-?\d+\.\d+|-?\d+', cleaned)
    if not match:
        raise ValueError(f"No number found in '{value_str}'")
    return float(match.group(0))


def main(output_path: str):
    # Embedding the relevant part of the table from the scenario
    table = {
        '2015 net revenue': '$ 293.9',
        '2016 net revenue': '$ 317.2',
    }

    revenue_2015 = parse_amount(table['2015 net revenue'])
    revenue_2016 = parse_amount(table['2016 net revenue'])

    growth_rate = (revenue_2016 - revenue_2015) / revenue_2015 * 100
    # Round to one decimal place as in the expected answer
    answer = f"{growth_rate:.1f}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute growth rate in net revenue for 2016.")
    parser.add_argument('--output', required=True, help='Path to write the answer.')
    args = parser.parse_args()
    main(args.output)