import argparse
import re

# Table data embedded as multiline string extracted from scenario description
TABLE_DATA = """
|2012|$ 52855|
|2013|46910|
|2014|42514|
|2015|22689|
|2016|3580|
|2017 and thereafter|966|
|total future minimum sponsorship and other marketing payments|$ 169514|
"""

def parse_table(table_text):
    """Parses the table text and returns a dict mapping the first column to its numeric value."""
    data = {}
    # Remove leading/trailing whitespace and split by line
    for line in table_text.strip().splitlines():
        line = line.strip()
        if not line or not line.startswith('|'):
            continue  # skip any malformed lines
        # Typical line structure: |2012|$ 52855|
        # Remove leading and trailing pipe, then split by '|' to get columns
        parts = line.strip('|').split('|')
        if len(parts) < 2:
            continue  # malformed row
        key = parts[0].strip().lower()  # use lower-case key for uniformity
        value_raw = parts[1]
        # Extract numeric component using regex to keep digits only
        numbers = re.findall(r"[\d,]+", value_raw)
        if not numbers:
            continue
        # join in case there were commas and convert to int
        number_str = ''.join(numbers)
        value = int(number_str)
        data[key] = value
    return data

def compute_percentage_for_2012(data):
    """Computes the percentage of 2012 future minimum payments to total future minimum payments."""
    # The keys we expect after lowering:
    year_2012_key = '2012'
    total_key = 'total future minimum sponsorship and other marketing payments'

    if year_2012_key not in data or total_key not in data:
        raise ValueError("Required keys not found in data.")

    year_value = data[year_2012_key]
    total_value = data[total_key]

    if total_value == 0:
        raise ZeroDivisionError("Total value cannot be zero.")

    percentage = (year_value / total_value) * 100
    # Round to one decimal place as shown in the expected answer (31.2%)
    return round(percentage, 1)

def generate_answer():
    data = parse_table(TABLE_DATA)
    percent_2012 = compute_percentage_for_2012(data)
    return f"{percent_2012}%"

def main():
    parser = argparse.ArgumentParser(description="Initial solution for computing the requested percentage.")
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be written.')
    args = parser.parse_args()

    answer = generate_answer()

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
