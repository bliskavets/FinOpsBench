import argparse, sys, re, math, json, textwrap

def parse_table(table_str):
    """Return dict mapping company name (lowercase stripped) -> int value (or None for '-')"""
    data = {}
    for line in table_str.strip().splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue  # skip non-table lines
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) != 2:
            continue
        name, value = parts
        if value == '-' or value == '':
            num = None
        else:
            # remove commas if they appear and cast to int
            num = int(value.replace(',', ''))
        data[name.lower()] = num
    return data


def compute_percentage(value, total):
    if total == 0:
        raise ValueError("Total cannot be zero when computing percentage")
    percent = value / total * 100
    # The expected answer in the sample is an integer percent rounded to nearest whole number.
    # Using conventional rounding (round half up)
    return int(round(percent))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The relevant portion of the provided table in the scenario description.
    table_str = textwrap.dedent('''
        |entergy arkansas|1494|
        |-|-|
        |entergy gulf states|1641|
        |entergy louisiana|943|
        |entergy mississippi|793|
        |entergy new orleans|403|
        |system energy|-|
        |entergy operations|2735|
        |entergy services|2704|
        |entergy nuclear operations|3245|
        |other subsidiaries|277|
        |total full-time|14235|
        |part-time|190|
        |total entergy|14425|
    ''')

    data = parse_table(table_str)

    entergy_gulf_states = data.get('entergy gulf states')
    total_full_time = data.get('total full-time')

    if entergy_gulf_states is None or total_full_time is None:
        raise ValueError("Necessary data not found in table")

    percent = compute_percentage(entergy_gulf_states, total_full_time)

    # Write the answer as a string with the percentage symbol as in the expected answer (e.g., "12%")
    answer = f"{percent}%"
    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    main()