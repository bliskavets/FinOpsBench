import argparse, re, json, math, textwrap, sys

def extract_first_decimal(text):
    """Return the first occurrence of a decimal number in text, with sign if present"""
    m = re.search(r"[-]?\d+\.\d+", text)
    if not m:
        raise ValueError(f"No decimal number found in: {text}")
    return float(m.group(0))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # The scenario description including the markdown table (triple back-ticks removed for convenience)
    scenario_text = textwrap.dedent("""
    table of contents the company receives a foreign tax credit ...
    ||2008|2007|2006|
    |-| -|-|-|
    |basic earnings ( losses ) per share|$ -8.99 ( 8.99 )|$ 9.32|$ 8.89|
    |diluted earnings ( losses ) per share|$ -8.99 ( 8.99 )|$ 9.24|$ 8.69|
    |weighted average common shares outstanding ( basic )|306.7|316.3|308.8|
    |weighted average common shares outstanding and dilutive potential common shares ( diluted )|306.7|319.1|315.9|
    weighted average common shares outstanding and dilutive potential common shares ( diluted ) 306.7 319.1 315.9 .
    """)

    # Locate the table rows we need
    lines = [ln.strip() for ln in scenario_text.splitlines() if '|' in ln]

    eps_line = None
    shares_line = None
    for ln in lines:
        if 'diluted earnings' in ln.lower() and 'per share' in ln.lower():
            eps_line = ln
        if 'weighted average common shares' in ln.lower() and 'dilutive potential' in ln.lower():
            shares_line = ln
    if eps_line is None or shares_line is None:
        raise RuntimeError("Required lines not found in the scenario text")

    # Split by '|' – first element is empty due to markdown table formatting (||2008...)
    eps_cells = [c.strip() for c in eps_line.split('|')]
    shares_cells = [c.strip() for c in shares_line.split('|')]

    # The 2008 column is after the descriptor cell; assuming structure: ['', 'descriptor', '2008', '2007', '2006', '']
    # But because of potential leading/ trailing empty cells, safely find the first numeric-containing cell after descriptor.
    def get_first_numeric_after_descriptor(cells):
        # cells[0] may be empty; descriptor at index 1
        for cell in cells[2:]:
            try:
                return extract_first_decimal(cell)
            except ValueError:
                continue
        raise ValueError("Numeric value for 2008 not found")

    eps_2008 = get_first_numeric_after_descriptor(eps_cells)
    shares_2008 = get_first_numeric_after_descriptor(shares_cells)

    # Net income (loss) = EPS * weighted average diluted shares
    net_income = abs(eps_2008) * shares_2008  # expressed in millions since shares are in millions

    # Round to one decimal as in provided answer
    answer = round(net_income, 1)

    # Write the answer to the output file as plain string
    with open(args.output, 'w') as f:
        f.write(str(answer))

if __name__ == "__main__":
    main()