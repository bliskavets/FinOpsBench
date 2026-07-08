import argparse, re, json, sys, textwrap

def extract_number(text_row):
    """Extracts the first signed integer or float number from a table row string."""
    # Remove commas that can appear inside numbers
    clean = text_row.replace(',', '')
    # Regex for signed number (with optional $ and parentheses)
    m = re.search(r'([-]?[\d.]+)', clean)
    if not m:
        raise ValueError(f"Cannot find number in row: {text_row}")
    return float(m.group(1))


def main(output_path: str):
    # Scenario text containing the table. In real evaluation this could be read from a file or passed in.
    scenario_text = textwrap.dedent(
        """
        |balance at may 31 2012|$ 67436|
        |-|-|
        |adjustments|-31781 ( 31781 )|
        |subtotal|35655|
        |payments|-35655 ( 35655 )|
        |balance at may 31 2013|$ 2014|
        """
    )

    # Split into table rows (lines that start and end with |)
    rows = [line for line in scenario_text.splitlines() if line.strip().startswith('|')]

    beginning_balance = None
    adjustments = None

    for row in rows:
        lower = row.lower()
        if 'balance at may 31 2012' in lower:
            beginning_balance = extract_number(row)
        elif '|adjustments|' in lower:
            # The adjustment line can have negative value with parentheses too.
            adjustments = extract_number(row)
    if beginning_balance is None or adjustments is None:
        raise RuntimeError("Failed to locate required figures in the table.")

    # The problem asks what portion (percentage) of the beginning balance is regulated through adjustments.
    portion = abs(adjustments) / beginning_balance  # absolute value because portion is magnitude
    percentage = round(portion * 100, 1)  # one decimal place

    answer = f"{percentage}%"

    with open(output_path, 'w') as f:
        f.write(answer)


def cli():
    parser = argparse.ArgumentParser(description="Compute portion of beginning balance regulated through adjustments.")
    parser.add_argument('--output', required=True, help='File to write the answer to.')
    args = parser.parse_args()
    main(args.output)


if __name__ == '__main__':
    cli()
