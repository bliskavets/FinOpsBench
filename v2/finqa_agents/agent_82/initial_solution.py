import argparse, re, json, sys, os

def extract_decrease(text: str) -> float:
    """Extract the decrease in pension expenses between 2018 and 2019 from the markdown table."""
    target_row_pattern = re.compile(r"\|\s*pension expense including special items noted below\s*\|")
    for line in text.split("\n"):
        if target_row_pattern.search(line.lower()):
            # Split by '|' keeping non‐empty cells
            cells = [c.strip() for c in line.split('|') if c.strip()]
            # Expect: [description, 2019 value, 2018 value]
            if len(cells) >= 3:
                val_2019 = float(re.sub(r'[^0-9.]+', '', cells[1]))
                val_2018 = float(re.sub(r'[^0-9.]+', '', cells[2]))
                return round(val_2018 - val_2019, 1)
    raise ValueError("Target row not found or could not parse values.")

SCENARIO_TEXT = """
|pension expense including special items noted below|$ 27.6|$ 91.8|
|settlements termination benefits and curtailments ( "special items" )|7.2|48.9|
|weighted average discount rate 2013 service cost|3.4% ( 3.4 % )|3.2% ( 3.2 % )|
|weighted average discount rate 2013 interest cost|3.4% ( 3.4 % )|2.9% ( 2.9 % )|
|weighted average expected rate of return on plan assets|6.4% ( 6.4 % )|6.9% ( 6.9 % )|
|weighted average expected rate of compensation increase|3.5% ( 3.5 % )|3.5% ( 3.5 % )|
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to save the answer')
    args = parser.parse_args()

    decrease = extract_decrease(SCENARIO_TEXT)
    answer = str(decrease)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()