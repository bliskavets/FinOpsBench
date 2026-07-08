import argparse, re, json, sys, os, math

def extract_numbers_from_row(row_line: str):
    """Given a markdown table row string, return list of floats extracted from the numeric cells"""
    # Split by pipe symbol. The markdown table starts and ends with '|'
    parts = row_line.strip().split('|')
    # Remove any empty elements from leading/trailing split due to edge pipes
    parts = [p.strip() for p in parts if p.strip()]
    # First part is the row header (description), remaining are year values
    numeric_cells = parts[1:]  # after description
    numbers = []
    for cell in numeric_cells:
        # remove $ , commas, parentheses etc.
        clean = re.sub(r'[$,]', '', cell)
        # If value is within parentheses, it is negative.
        if re.match(r'^-?\(?[0-9.]+\)?$', clean):
            pass  # fallback
        # detect parentheses for negative values
        if '(' in clean and ')' in clean:
            clean_num = clean.replace('(', '').replace(')', '').strip()
            sign = -1
        else:
            clean_num = clean
            sign = 1
        try:
            value = float(clean_num)
            numbers.append(sign * value)
        except ValueError:
            # skip non numeric cell
            continue
    return numbers


def compute_average(values):
    if not values:
        raise ValueError('No numeric values extracted for the row.')
    return sum(values) / len(values)


def main(output_path: str):
    # Embedded scenario with table (excerpt relevant for parsing)
    scenario_with_table = """
|in millions|fiscal year 2019|fiscal year 2018|fiscal year 2017|
|-|-|-|-|
|net gain ( loss ) onmark-to-marketvaluation of commodity positions|$ -39.0 ( 39.0 )|$ 14.3|$ -22.0 ( 22.0 )|
|net loss on commodity positions reclassified from unallocated corporate items to segmentoperating profit|10.0|11.3|32.0|
|netmark-to-marketrevaluation of certain grain inventories|-7.0 ( 7.0 )|6.5|3.9|
|netmark-to-marketvaluation of certain commodity positions recognized in unallocated corporate items|$ -36.0 ( 36.0 )|$ 32.1|$ 13.9|
"""
    target_row_keyword = 'net loss on commodity positions reclassified'
    target_line = None
    for line in scenario_with_table.splitlines():
        if target_row_keyword in line.lower():
            target_line = line
            break
    if target_line is None:
        raise RuntimeError('Target row not found in scenario.')
    numbers = extract_numbers_from_row(target_line)
    avg_value = compute_average(numbers)
    # Round to one decimal place as per provided correct answer format
    answer = f"{round(avg_value, 1)}"
    # Write to output file
    with open(output_path, 'w') as f_out:
        f_out.write(answer)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Initial solution to compute average net loss on commodity positions reclassified.')
    parser.add_argument('--output', required=True, help='Path to output file where answer will be written')
    args = parser.parse_args()
    main(args.output)
