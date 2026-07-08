import argparse, re, textwrap, json, sys

def extract_numbers_from_row(row: str):
    """Given a markdown row line that starts and ends with '|', return list of stripped cell contents"""
    cells = row.strip().strip('|').split('|')
    # Strip whitespace
    cells = [c.strip() for c in cells]
    return cells


def parse_table_for_values(scenario_text: str):
    """Parse the markdown table embedded in the scenario text and return the public and consolidated
    goodwill balances for 31 December 2014 as floats."""
    lines = scenario_text.splitlines()
    target_public = None
    target_consolidated = None

    for line in lines:
        if line.startswith('|') and 'balance at december 31 2014' in line.lower():
            cells = extract_numbers_from_row(line)
            try:
                # According to the table structure:
                # index 3 -> public, index 5 -> consolidated
                public_str = cells[3]
                consolidated_str = cells[5]
                # Remove dollar signs, commas and spaces
                public_val = float(re.sub(r'[^0-9.\-]', '', public_str))
                consolidated_val = float(re.sub(r'[^0-9.\-]', '', consolidated_str))
                target_public = public_val
                target_consolidated = consolidated_val
            except (IndexError, ValueError):
                continue
            break

    if target_public is None or target_consolidated is None:
        raise ValueError("Could not find the required balances in the scenario text.")

    return target_public, target_consolidated


def compute_percentage(public_val: float, consolidated_val: float) -> str:
    percentage = public_val / consolidated_val * 100
    # Round to one decimal place as in the correct answer
    rounded = round(percentage, 1)
    # Ensure one decimal digit formatting
    return f"{rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer string')
    args = parser.parse_args()

    # The scenario text containing the markdown table (excerpt needed for the calculation)
    scenario_text = textwrap.dedent("""
    |( in millions )|corporate|small business ( 2 )|public|other ( 4 )|consolidated|
    |-|-|-|-|-|-|
    |balance at december 31 2014 ( 1 )|$ 1045.9|$ 185.9|$ 911.3|$ 74.5|$ 2217.6|
    |foreign currency translation|2014|2014|2014|-22.4 ( 22.4 )|-22.4 ( 22.4 )|
    |acquisition|2014|2014|2014|305.2|305.2|
    |balance at december 31 2015 ( 1 )|1045.9|185.9|911.3|357.3|2500.4|
    |foreign currency translation|2014|2014|2014|-45.4 ( 45.4 )|-45.4 ( 45.4 )|
    |cdw advanced services allocation ( 3 )|28.2|2014|18.3|-46.5 ( 46.5 )|2014|
    |balance at december 31 2016 ( 1 )|1074.1|185.9|929.6|265.4|2455.0|
    |foreign currency translation|2014|2014|2014|24.6|24.6|
    |balances as of december 31 2017 ( 1 )|$ 1074.1|$ 185.9|$ 929.6|$ 290.0|$ 2479.6|
    """)

    public_val, consolidated_val = parse_table_for_values(scenario_text)
    answer = compute_percentage(public_val, consolidated_val)

    with open(args.output, 'w') as f:
        f.write(answer)

    # Also print to stdout for convenience when running standalone
    print(answer)


if __name__ == '__main__':
    main()
