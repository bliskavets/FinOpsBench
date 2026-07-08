import re
import argparse


def extract_number(pattern: str, text: str) -> float:
    """Extract first occurrence of a monetary number from text based on regex pattern."""
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found in text")
    # remove commas and possible dollar signs/spaces and parse as float
    num_str = match.group(1).replace(',', '')
    return float(num_str)


def main():
    parser = argparse.ArgumentParser(description="Compute percent of in-service real estate assets allocation (Dec 2007 purchase).")
    parser.add_argument("--output", required=True, help="Path to output file to write the answer.")
    args = parser.parse_args()

    # Scenario excerpt (would normally be provided separately; embedded here for initial solution)
    scenario_text = (
        "in december 2007 , in order to further establish our property positions around strategic port locations , "
        "we purchased a portfolio of five industrial buildings in seattle , virginia and houston , as well as approximately "
        "161 acres of undeveloped land and a 12-acre container storage facility in houston . "
        "the total price was $ 89.7 million and was financed in part through assumption of secured debt that had a fair value of $ 34.3 million . "
        "of the total purchase price , $ 64.1 million was allocated to in-service real estate assets , $ 20.0 million was allocated to undeveloped land and the container storage facility , $ 5.4 million was allocated to lease related intangible assets , "
        "and the remaining amount was allocated to acquired working capital related assets and liabilities ."
    )

    # Extract the total purchase price and the amount allocated to in-service real estate assets
    total_price = extract_number(r"total price was \$\s*([0-9]+\.?[0-9]*)", scenario_text)
    in_service_alloc = extract_number(r"\$\s*([0-9]+\.?[0-9]*) million was allocated to in-service real estate assets", scenario_text)

    # Compute percentage
    percent = (in_service_alloc / total_price) * 100

    # Round to one decimal place as appears in correct answer
    percent_rounded = round(percent, 1)
    answer = f"{percent_rounded}%"

    # Write answer to output file
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()