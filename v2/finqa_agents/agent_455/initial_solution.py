import argparse
import re

# The scenario table as a raw multiline string
TABLE_RAW = """
|named executive officer|base salary|target as percentage of base salary|payout as percentage of target|2017 annualincentive award|
|-|-|-|-|-|
|a . christopher bakken iii|$ 620125|70% ( 70 % )|129% ( 129 % )|$ 559973|
|marcus v . brown|$ 630000|70% ( 70 % )|129% ( 129 % )|$ 568890|
|leo p . denault|$ 1230000|135% ( 135 % )|129% ( 129 % )|$ 2142045|
|haley r . fisackerly|$ 355300|40% ( 40 % )|119% ( 119 % )|$ 169123|
|andrew s . marsh|$ 600000|70% ( 70 % )|129% ( 129 % )|$ 541800|
|phillip r . may jr .|$ 366150|60% ( 60 % )|137% ( 137 % )|$ 300000|
|sallie t . rainer|$ 328275|40% ( 40 % )|119% ( 119 % )|$ 156259|
|charles l . rice jr .|$ 286424|40% ( 40 % )|79% ( 79 % )|$ 91000|
|richard c . riley|$ 344200|40% ( 40 % )|204% ( 204 % )|$ 280661|
|roderick k . west|$ 675598|70% ( 70 % )|129% ( 129 % )|$ 610065|
"""

def extract_base_salaries(table_raw: str):
    """Parse the raw markdown-like table and return a list of base salaries as integers."""
    salaries = []
    # a line that starts with '|' and has '$' inside represents a data row
    lines = [line.strip() for line in table_raw.strip().split('\n') if line.strip()]

    # Skip header (first two lines)
    data_lines = lines[2:]  # after header and delimiter

    for line in data_lines:
        # Split by '|' and fetch the second column (index 2 after leading pipe empty?)
        parts = [col.strip() for col in line.strip('|').split('|')]
        if len(parts) < 2:
            continue
        base_salary_field = parts[1]  # second column
        # Extract numbers using regex
        match = re.search(r"[\d,]+", base_salary_field.replace(',', ''))
        if match:
            number_str = match.group().replace(',', '')
            try:
                salary = int(number_str)
                salaries.append(salary)
            except ValueError:
                continue
    return salaries


def compute_difference_highest_second_highest(salaries):
    """Return the difference between the max and second max in the list."""
    if len(salaries) < 2:
        raise ValueError("Need at least two salary values to compute the difference.")
    sorted_sals = sorted(salaries, reverse=True)
    return sorted_sals[0] - sorted_sals[1]


def main():
    parser = argparse.ArgumentParser(description="Compute answer for salary difference question.")
    parser.add_argument("--output", required=True, help="Path to the output file to write the answer.")
    args = parser.parse_args()

    salaries = extract_base_salaries(TABLE_RAW)
    answer = compute_difference_highest_second_highest(salaries)

    # write answer as string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
