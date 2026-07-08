import argparse
import re

def parse_table_and_compute_difference(table_str):
    # Split table into lines
    lines = [line.strip() for line in table_str.strip().splitlines() if line.strip()]
    header_processed = False
    for line in lines:
        # We are interested in the line that contains the effective rate description
        if 'effective income tax rate for continuing operations' in line.lower():
            # The cells are separated by '|' in markdown table
            cells = [c.strip() for c in line.strip('|').split('|')]
            # Expected format: [description, 2006, 2005, 2004]
            if len(cells) < 4:
                raise ValueError("Unexpected table format; not enough columns found.")
            val_2006_raw = cells[1]
            val_2005_raw = cells[2]

            # Extract the numeric value (e.g., 44.8 from '44.8% ( 44.8 % )')
            def extract_number(s):
                match = re.search(r"[-+]?[0-9]*\.?[0-9]+", s)
                if not match:
                    raise ValueError(f"No numeric value found in cell '{s}'")
                return float(match.group())

            val_2006 = extract_number(val_2006_raw)
            val_2005 = extract_number(val_2005_raw)

            difference = round(val_2006 - val_2005, 1)  # one decimal place as shown in expected answer
            return f"{difference}%\n"

    raise ValueError("Row with effective income tax rate not found in table.")


def main():
    parser = argparse.ArgumentParser(description="Compute the increase in effective income tax rate from 2005 to 2006.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # The portion of the scenario that contains the markdown table
    table_markdown = """
||2006|2005|2004|
|-|-|-|-|
|statutory u.s . income tax rate|35.0% ( 35.0 % )|35.0% ( 35.0 % )|35.0% ( 35.0 % )|
|effects of foreign operations including foreign tax credits|9.9|-0.8 ( 0.8 )|0.5|
|state and local income taxes net of federal income tax effects|1.9|2.5|1.6|
|other tax effects|-2.0 ( 2.0 )|-0.4 ( 0.4 )|-0.9 ( 0.9 )|
|effective income tax rate for continuing operations|44.8% ( 44.8 % )|36.3% ( 36.3 % )|36.2% ( 36.2 % )|
"""

    answer = parse_table_and_compute_difference(table_markdown)

    # Write the answer to the specified output file
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer)

if __name__ == "__main__":
    main()