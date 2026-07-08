import argparse
import re

SCENARIO_DESCRIPTION = """
part i the following table details the growth in global weighted average berths and the global , north american and european cruise guests over the past five years : weighted-average supply of berths marketed globally ( 1 ) royal caribbean cruises ltd .
 total berths global cruise guests ( 1 ) north american cruise guests ( 2 ) european cruise guests ( 3 ) .

----
Table:

|year|weighted-averagesupply ofberthsmarketedglobally ( 1 )|royal caribbean cruises ltd . total berths|globalcruiseguests ( 1 )|north americancruiseguests ( 2 )|europeancruiseguests ( 3 )|
|-|-|-|-|-|-|
|2009|363000|84050|17340000|10198000|5000000|
|2010|391000|92300|18800000|10781000|5540000|
|2011|412000|92650|20227000|11625000|5894000|
|2012|425000|98650|20898000|11640000|6139000|
|2013|432000|98750|21300000|11816000|6399000|
----
"""

def extract_table_lines(text: str):
    """Return a list of lines that belong to the markdown table."""
    lines = text.splitlines()
    in_table = False
    table_lines = []
    for ln in lines:
        if ln.strip().startswith('|year|'):
            in_table = True
        if in_table:
            # Collect every line that starts with '|' (typical markdown row)
            if ln.strip().startswith('|'):
                table_lines.append(ln.strip())
            else:
                # The table ends right before the trailing '----' delimiter
                if ln.strip().startswith('----'):
                    break
    return table_lines

def parse_table(scenario_text):
    """Parse the markdown table into a list of dictionaries."""
    table_lines = extract_table_lines(scenario_text)
    if not table_lines:
        raise ValueError("No table detected in scenario description")

    header_line = table_lines[0]
    headers = [h.strip() for h in header_line.strip('|').split('|')]

    # The second line is the markdown separator (| - | - | ...), skip it
    data_lines = table_lines[2:]
    records = []
    for ln in data_lines:
        # Skip any empty or malformed lines
        if not ln or not ln.startswith('|'):
            continue
        parts = [p.strip() for p in ln.strip('|').split('|')]
        if len(parts) != len(headers):
            continue  # Skip rows that do not match header length
        record = {headers[i]: parts[i] for i in range(len(headers))}
        records.append(record)
    return records

def calculate_percentage(records, year="2013") -> float:
    """Calculate Royal Caribbean's share of global berths for the specified year."""
    for rec in records:
        if rec.get('year') == year:
            global_berths = float(rec['weighted-averagesupply ofberthsmarketedglobally ( 1 )'])
            rccl_berths = float(rec['royal caribbean cruises ltd . total berths'])
            return rccl_berths / global_berths * 100
    raise ValueError(f"Year {year} not found in table records")

def main(output_path: str):
    records = parse_table(SCENARIO_DESCRIPTION)
    percentage = calculate_percentage(records, year="2013")
    answer = f"{percentage:.2f}%"  # format to two decimals with trailing %
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute Royal Caribbean global berth percentage for 2013")
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()
    main(args.output)