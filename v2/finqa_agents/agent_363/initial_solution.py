import argparse, re, textwrap, sys

def extract_value(line):
    """From a table line, extract the first standalone numeric value (may include sign and decimal) which represents the
    accumulated other comprehensive earnings (loss) column value. We assume the value appears after possible "$" sign.
    E.g. "$ -100.7 ( 100.7 )"  -> -100.7
    """
    # Remove commas and $ symbols for easier parsing
    cleaned = line.replace(',', '')
    # Find pattern: optional $ and spaces, optional sign, digits, optional decimal part
    match = re.search(r"[-]?\d+\.\d+|[-]?\d+", cleaned)
    if match:
        return float(match.group())
    raise ValueError(f"No numeric value found in line: {line}")


def main(output_path: str):
    # Raw table text copied from scenario (for reproducibility of logic)
    table_text = textwrap.dedent(
        """
        |( $ in millions )|foreign currency translation|pension and other postretirement items net of tax|effective financial derivatives net of tax|accumulated other comprehensive earnings ( loss )|
        |-|-|-|-|-|
        |december 31 2004|$ 148.9|$ -126.3 ( 126.3 )|$ 10.6|$ 33.2|
        |2005 change|-74.3 ( 74.3 )|-43.6 ( 43.6 )|-16.0 ( 16.0 )|-133.9 ( 133.9 )|
        |december 31 2005|74.6|-169.9 ( 169.9 )|-5.4 ( 5.4 )|-100.7 ( 100.7 )|
        |2006 change|57.2|55.9|6.0|119.1|
        |effect of sfas no . 158 adoption ( a )|2013|-47.9 ( 47.9 )|2013|-47.9 ( 47.9 )|
        |december 31 2006|131.8|-161.9 ( 161.9 )|0.6|-29.5 ( 29.5 )|
        |2007 change|90.0|57.9|-11.5 ( 11.5 )|136.4|
        |december 31 2007|$ 221.8|$ -104.0 ( 104.0 )|$ -10.9 ( 10.9 )|$ 106.9|
        """
    )

    # Split into lines, find the rows we need
    value_2005 = None
    value_2006 = None
    for raw_line in table_text.splitlines():
        line = raw_line.lower()
        if line.startswith("|december 31 2005"):
            # The last cell before the ending '|' contains the accumulated earnings figure
            # Split by '|' to isolate cells
            cells = raw_line.split('|')
            if len(cells) >= 6:
                target_cell = cells[-2]  # second last element (last is empty due to trailing '|')
            else:
                target_cell = cells[-1]
            value_2005 = extract_value(target_cell)
        elif line.startswith("|december 31 2006"):
            cells = raw_line.split('|')
            if len(cells) >= 6:
                target_cell = cells[-2]
            else:
                target_cell = cells[-1]
            value_2006 = extract_value(target_cell)

    if value_2005 is None or value_2006 is None:
        raise RuntimeError("Failed to locate necessary values in the table.")

    # Compute percentage change
    change = value_2006 - value_2005
    percentage_change = (change / abs(value_2005)) * 100

    # Round to nearest whole number as per provided correct answer format
    answer = f"{round(percentage_change)}%"

    # Write to output file
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage change in accumulated other comprehensive earnings (loss) between 2005 and 2006.")
    parser.add_argument('--output', type=str, required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)
