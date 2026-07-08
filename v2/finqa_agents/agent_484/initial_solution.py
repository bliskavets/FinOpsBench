import re, argparse, json, sys, textwrap

def extract_value(pattern: str, text: str) -> float:
    """Helper to extract a float value (in millions) using regex pattern."""
    match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    return float(match.group(1))

def compute_percentage(total: float, part: float) -> str:
    percent = round(part / total * 100, 1)
    # Ensure formatting with one decimal place and % sign
    return f"{percent}%"

def main(output_path: str):
    # Scenario description (truncated to the relevant portion for clarity)
    scenario_text = textwrap.dedent(
        """
        as approximately 161 acres of undeveloped land and a 12-acre container storage facility in houston .
        the total price was $ 89.7 million and was financed in part through assumption of secured debt that had a fair value of $ 34.3 million .
        of the total purchase price , $ 64.1 million was allocated to in-service real estate assets , $ 20.0 million was allocated to undeveloped land and the container storage facility , $ 5.4 million was allocated to lease related intangible assets , and the remaining amount was allocated to acquired working capital related assets and liabilities .
        """
    )

    # Regex patterns to capture numeric values (in millions)
    total_price_pattern = r"total [^$]*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million"
    in_service_pattern = r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million\s*was allocated to in-service real estate assets"

    total_price = extract_value(total_price_pattern, scenario_text)
    in_service_allocation = extract_value(in_service_pattern, scenario_text)

    answer = compute_percentage(total_price, in_service_allocation)

    # Write answer to the specified output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution to compute the percentage allocated to in-service real estate assets.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    try:
        main(args.output)
    except Exception as e:
        # If anything goes wrong, write error to stderr and exit with non-zero status
        sys.stderr.write(str(e) + "\n")
        sys.exit(1)