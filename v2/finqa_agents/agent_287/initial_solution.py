import argparse, re, json, sys, math

def parse_table(table_text):
    """Parse a pipe separated table excerpt and return a mapping of row label -> numeric value."""
    result = {}
    for line in table_text.strip().splitlines():
        # remove surrounding whitespace
        line = line.strip()
        if not line or line.startswith('----'):
            continue
        # Expect something like "label|value|" (pipes may vary)
        parts = [p.strip() for p in line.split('|') if p.strip()]
        if len(parts) < 2:
            continue
        label, value_raw = parts[0].lower(), parts[1]
        # Remove $ , and parentheses
        value_clean = value_raw.replace('$', '').replace(',', '')
        is_negative = False
        if '(' in value_clean and ')' in value_clean:
            is_negative = True
            value_clean = value_clean.replace('(', '').replace(')', '')
        try:
            value = float(re.findall(r"-?\d+\.?\d*", value_clean)[0])
        except IndexError:
            # could not find number
            continue
        if is_negative:
            value *= -1
        result[label] = value
    return result

def compute_percentage(values):
    """Compute % of total identifiable net assets over (net assets + identified intangible assets + goodwill)."""
    try:
        net_assets = values['total identifiable net assets']
        intangible = values['identified intangible assets']
        goodwill = values['goodwill']
    except KeyError as e:
        raise ValueError(f"Missing expected key in table: {e}")

    denominator = net_assets + intangible + goodwill
    if denominator == 0:
        raise ValueError("Denominator evaluates to zero, cannot compute percentage.")
    pct = (net_assets / denominator) * 100
    # round to one decimal place per the example answer
    pct_rounded = round(pct, 1)
    return pct_rounded


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Embedded table extracted from the scenario description
    table_text = """
    cash and cash equivalents|$ 7540|
    property and equipment|5943|
    identified intangible assets|188294|
    other assets|22278|
    deferred income taxes|-48448|
    other liabilities|-31250|
    total identifiable net assets|144357|
    goodwill|264844|
    total purchase consideration|$ 409201|
    """

    values = parse_table(table_text)
    pct_value = compute_percentage(values)
    answer = f"{pct_value}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
