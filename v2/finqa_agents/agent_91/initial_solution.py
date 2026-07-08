import argparse
import re
import sys
from pathlib import Path

def extract_numbers(text: str):
    """Extract the number of authorised shares of common stock and its par value."""
    # look for pattern "( 1 ) <number> shares of common stock"
    shares_match = re.search(r"\(\s*1\s*\)\s*([0-9,]+)\s*shares of common stock", text, re.IGNORECASE)
    if not shares_match:
        raise ValueError("Could not find authorised number of shares in the scenario description")
    shares_str = shares_match.group(1).replace(',', '')
    shares = int(shares_str)

    # look for pattern "par value $ <value> per share"
    par_match = re.search(r"par value \$\s*([0-9]*\.?[0-9]+)\s*per share", text, re.IGNORECASE)
    if not par_match:
        raise ValueError("Could not find par value in the scenario description")
    par_value = float(par_match.group(1))

    return shares, par_value


def compute_total_par_value(shares: int, par_value: float) -> int:
    """Return the total par value if all authorised shares were issued (rounded to integer)."""
    total = shares * par_value
    # Since par value is in dollars and should be an exact cents-free amount here, convert to int safely
    return int(round(total))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The scenario description from the prompt
    scenario_description = (
        "the company is authorized to issue ( 1 ) 525000000 shares of common stock , par value $ 0.25 per share , "
        "and ( 2 ) 25000000 shares of preferred stock , without par value . holders of the company 2019s common stock "
        "are entitled to such dividends as may be declared by the company 2019s board of directors out of funds legally "
        "available for such purpose ."
    )

    shares, par_value = extract_numbers(scenario_description)
    total_par_value = compute_total_par_value(shares, par_value)

    output_path = Path(args.output)
    output_path.write_text(str(total_par_value))


if __name__ == "__main__":
    main()
