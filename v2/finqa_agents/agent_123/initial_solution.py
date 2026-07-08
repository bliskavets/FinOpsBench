import argparse
import re

def clean_number(value: str) -> float:
    """Remove unwanted characters and convert to float."""
    # Remove $ , commas, parentheses, percentage signs and spaces
    cleaned = re.sub(r'[\$,()%]', '', value).strip()
    if cleaned == '':
        return 0.0
    return float(cleaned)


def extract_operating_income(table_text: str):
    """Extract operating income figures for 2014 and 2013 from the markdown table."""
    lines = table_text.splitlines()
    for line in lines:
        if '|' in line and 'operating income' in line.lower():
            # Split the markdown row by '|'
            parts = [part.strip() for part in line.split('|') if part.strip()]
            # Expected parts: ['operating income', '1648', '1540', '1493']
            if len(parts) >= 4:
                income_2014 = clean_number(parts[1])
                income_2013 = clean_number(parts[2])
                return income_2014, income_2013
    raise ValueError("Operating income row not found in the provided table text.")


def compute_growth_rate(value_new: float, value_old: float) -> str:
    """Compute percentage growth rate rounded to one decimal place and return as a string with percent sign."""
    growth = (value_new - value_old) / value_old * 100
    return f"{growth:.1f}%"


def main(output_path: str):
    # Embedded scenario containing the markdown table.
    scenario_text = """
|years ended december 31 ( millions except percentage data )|2014|2013|2012|
|-|-|-|-|
|revenue|$ 7834|$ 7789|$ 7632|
|operating income|1648|1540|1493|
|operating margin|21.0% ( 21.0 % )|19.8% ( 19.8 % )|19.6% ( 19.6 % )|
"""

    income_2014, income_2013 = extract_operating_income(scenario_text)
    answer = compute_growth_rate(income_2014, income_2013)

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute growth rate of operating income from 2013 to 2014.")
    parser.add_argument('--output', required=True, help='Path to the file where the answer will be written.')
    args = parser.parse_args()

    main(args.output)