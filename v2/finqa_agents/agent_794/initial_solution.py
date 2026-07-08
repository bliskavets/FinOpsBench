import argparse
import re

SCENARIO_STR = """
advance auto parts , inc .
schedule ii - valuation and qualifying accounts ( in thousands ) allowance for doubtful accounts receivable : balance at beginning of period charges to expenses deductions balance at end of period january 3 , 2015 $ 13295 $ 17182 $ ( 14325 ) ( 1 ) $ 16152 january 2 , 2016 16152 22067 ( 12461 ) ( 1 ) 25758 december 31 , 2016 25758 24597 ( 21191 ) ( 1 ) 29164 ( 1 ) accounts written off during the period .
these amounts did not impact the company 2019s statement of operations for any year presented .
note : other valuation and qualifying accounts have not been reported in this schedule because they are either not applicable or because the information has been included elsewhere in this report. .

----
Table:

|allowance for doubtful accounts receivable:|balance atbeginningof period|charges toexpenses|deductions||balance atend ofperiod|
|-|-|-|-|-|-|
|january 3 2015|$ 13295|$ 17182|$ -14325 ( 14325 )|-1 ( 1 )|$ 16152|
|january 2 2016|16152|22067|-12461 ( 12461 )|-1 ( 1 )|25758|
|december 31 2016|25758|24597|-21191 ( 21191 )|-1 ( 1 )|29164|
----
"""

def extract_numeric(value: str) -> int:
    """Helper to turn values like '$ 13,295', '$ -14,325 ( 14325 )', etc. into int."""
    # Remove dollar signs, commas, parentheses and anything that is not digit or minus sign
    cleaned = re.sub(r"[^0-9\-]", "", value)
    # Handle empty string
    if cleaned == "":
        return 0
    return int(cleaned)


def parse_table(scenario_text: str):
    """Parse the markdown table in the scenario and return list of rows as dicts."""
    lines = scenario_text.splitlines()
    # find lines that start with '|'
    table_lines = [ln.strip() for ln in lines if ln.strip().startswith('|')]
    # Ignore the header (first three lines)
    data_lines = [ln for ln in table_lines if not re.match(r"\|\-*\|", ln)]
    # Remove header row itself (the one containing textual headers)
    if data_lines:
        # first line is header row starting with |january 3 2015| ... actually contains data (not header) in this example
        pass
    rows = []
    for ln in data_lines:
        # Split by '|' and remove first/last empty if exists
        parts = [p.strip() for p in ln.split('|') if p.strip() != '']
        if len(parts) < 6:
            continue  # skip malformed lines
        date = parts[0].lower()
        begin_balance = extract_numeric(parts[1])
        end_balance = extract_numeric(parts[5])
        rows.append({'date': date, 'begin': begin_balance, 'end': end_balance})
    return rows


def compute_percentage_change(begin: int, end: int) -> float:
    if begin == 0:
        raise ValueError("Beginning balance cannot be zero for percentage change calculation.")
    return round((end - begin) / begin * 100, 1)


def main(output_path: str):
    rows = parse_table(SCENARIO_STR)
    # Find the row that corresponds to the year "2015" – the wording "during 2015" implies the fiscal year ending January 3 2015
    target_row = None
    for row in rows:
        if 'january 3 2015' in row['date']:
            target_row = row
            break
    if target_row is None:
        raise ValueError("Could not locate data for 2015 in the scenario text.")

    pct_change = compute_percentage_change(target_row['begin'], target_row['end'])
    answer = f"{pct_change}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer to')
    args = parser.parse_args()
    main(args.output)
