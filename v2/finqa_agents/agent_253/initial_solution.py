import argparse, re, json, sys

def parse_table(table_text):
    rows = []
    for line in table_text.splitlines():
        # each data row begins with a pipe character followed by year/period
        if re.match(r"\|.*\|", line):
            parts = [p.strip() for p in line.strip().strip('|').split('|')]
            if len(parts) >= 3 and parts[0]:
                rows.append(parts[:3])  # year/period, us, international
    return rows

def extract_international_average(rows, period_label):
    for yr, us_val, intl_val in rows:
        if yr.replace(' ', '') == period_label.replace(' ', ''):
            # remove $ , commas and spaces
            clean = re.sub(r'[\$,]', '', intl_val).strip()
            try:
                value = float(clean)
            except ValueError:
                # handle values like "308.3" without $ sign
                value = float(clean)
            # period 2025-2029 is 5 years
            avg = value / 5
            # round to two decimals as in expected answer
            return round(avg, 2)
    raise ValueError(f"Period {period_label} not found in table")

def main(output_path):
    table_text = """
| |u.s .|international|
|-|-|-|
|2020|$ 166.8|$ 47.9|
|2021|160.0|49.1|
|2022|166.0|50.1|
|2023|170.1|54.3|
|2024|174.1|58.0|
|2025-2029|919.9|308.3|
"""
    rows = parse_table(table_text)
    avg = extract_international_average(rows, '2025-2029')
    with open(output_path, 'w') as f:
        f.write(str(avg))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)
