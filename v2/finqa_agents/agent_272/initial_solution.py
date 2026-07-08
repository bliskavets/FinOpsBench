import argparse, re, sys, math

def extract_amount(text):
    """Given a string like "$ 543437" or "-66594 ( 66594 )", return the absolute numeric value as int."""
    # remove dollar signs, commas, parentheses and keep leading minus if exists
    cleaned = text.replace("$", "").replace(",", "").strip()
    # if there are parentheses we keep the first number outside or inside paren?
    # The pattern may be like "-66594 ( 66594 )" – we want -66594 or 66594 absolute; for percentage, sign doesn't matter (total positive)
    # For our two target rows amounts are positive, so just take first number
    match = re.search(r"-?\d+", cleaned)
    if not match:
        raise ValueError(f"Cannot parse numeric value from '{text}'")
    return int(match.group())


def main(output_path: str):
    # Embedded table (exact rows relevant). In real situation this could come from file or other source.
    table = """
    |cash paid|$ 543437|
    |fair value of assumed equity awards allocated to purchase consideration|6797|
    |total purchase consideration|$ 550234|
    |goodwill|316263|
    |identifiable intangibles assets acquired|184300|
    |cash and other assets acquired|116265|
    |debt and liabilities assumed|-66594 ( 66594 )|
    |total purchase allocation|$ 550234|
    """

    # Parse table rows
    amounts = {}
    for line in table.strip().splitlines():
        parts = [p.strip() for p in line.split('|') if p.strip()]
        if len(parts) != 2:
            continue
        label, value_text = parts
        amounts[label.lower()] = extract_amount(value_text)

    try:
        intangibles = amounts['identifiable intangibles assets acquired']
        total_allocation = amounts['total purchase allocation']
    except KeyError as e:
        print(f"Missing expected key in table: {e}", file=sys.stderr)
        sys.exit(1)

    percentage = int(round((intangibles / total_allocation) * 100))  # nearest whole percent
    answer = f"{percentage}%"

    with open(output_path, 'w') as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)