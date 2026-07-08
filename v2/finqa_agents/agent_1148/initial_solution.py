import argparse, re, sys, json, textwrap

def extract_numbers_from_row(row: str):
    """Return list of numeric strings from a markdown table row."""
    # remove dollar signs, commas and parentheses
    cleaned = row.replace("$", "").replace(",", "")
    # split by pipe
    parts = [p.strip() for p in cleaned.split("|") if p.strip()]
    # parts[0] is the descriptor, the rest should be numbers (or dashes)
    nums = []
    for p in parts[1:]:
        # allow cells like "-" or empty
        m = re.search(r"(-?\d+\.?\d*)", p)
        if m:
            nums.append(m.group(1))
    return nums


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Table as it appears in the scenario description (markdown like)
    table_md = textwrap.dedent("""
    |( in millions )|2019|2020 - 2021|2022 - 2023|thereafter|total|
    |-|-|-|-|-|-|
    |long-term debt including interest ( 1 )|$ 508|$ 1287|$ 3257|$ 8167|$ 13219|
    |operating leases|167|244|159|119|689|
    |data acquisition|289|467|135|4|895|
    |purchase obligations ( 2 )|17|22|15|8|62|
    |commitments to unconsolidated affiliates ( 3 )|2014|2014|2014|2014|2014|
    |benefit obligations ( 4 )|25|27|29|81|162|
    |uncertain income tax positions ( 5 )|17|2014|2014|2014|17|
    |total|$ 1023|$ 2047|$ 3595|$ 8379|$ 15044|
    """)

    # Locate the row for long-term debt including interest
    target_row = None
    for line in table_md.splitlines():
        if line.lower().startswith('|long-term debt including interest'):
            target_row = line
            break
    if target_row is None:
        raise ValueError('Target row not found')

    numbers = extract_numbers_from_row(target_row)
    # numbers order: 2019, 2020-2021, 2022-2023, thereafter, total
    if len(numbers) < 5:
        raise ValueError('Unexpected number of numeric cells in target row')
    value_2019 = float(numbers[0])
    total_value = float(numbers[4])

    percent = round((value_2019 / total_value) * 100, 2)

    answer = f"{percent}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()