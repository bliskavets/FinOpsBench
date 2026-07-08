import argparse
import re

table_str = """|apple inc .|$ 100|$ 163|$ 250|$ 335|$ 589|$ 431|"""

def extract_dollar_values(row: str):
    """Extracts the numeric values from a markdown table row like
    |apple inc .|$ 100|$ 163| ... |$ 431| and returns them as a list of floats."""
    # Split by | and strip spaces
    parts = [p.strip() for p in row.strip().split('|') if p.strip()]
    # The first part should be the company name, the rest are dollar values in the form "$ 100"
    numeric_values = []
    for part in parts[1:]:  # skip company name
        # Remove $ sign and commas, convert to float
        number = float(re.sub(r'[^0-9.]', '', part))
        numeric_values.append(number)
    return numeric_values


def calculate_total_return(values):
    """Given a list of yearly cumulative dollar values (starting with $100 invested),
    calculate the cumulative return percentage between the first and last values."""
    if not values or len(values) < 2:
        raise ValueError("Need at least a start and end value to compute return.")
    start_value = values[0]
    end_value = values[-1]
    return_percent = (end_value - start_value) / start_value * 100
    return round(return_percent)  # rounding to nearest whole percent as per example


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Extract Apple Inc. numbers from the markdown row
    apple_values = extract_dollar_values(table_str)

    # Calculate six-year total shareholder return
    total_return = calculate_total_return(apple_values)

    answer = f"{total_return}%"

    # Write answer to output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()