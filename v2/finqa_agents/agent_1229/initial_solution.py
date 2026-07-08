import argparse
import re

def parse_table(table_str):
    """Parses a simple markdown table and returns a dict of row_name -> {year: value}"""
    lines = [l.strip() for l in table_str.strip().split('\n') if l.strip()]
    # The header line is like ||2013|2012|
    header = lines[0].strip('|').split('|')
    years = [h.strip() for h in header if h.strip()]  # ["2013", "2012"]

    data = {}
    for row in lines[2:]:  # skip header and the separator
        parts = row.strip('|').split('|')
        # first cell is the row label
        label = parts[0].strip()
        # remaining cells correspond to years
        values = [p.strip() for p in parts[1:]]
        if len(values) != len(years):
            continue  # malformed row, skip
        data[label] = {years[i]: int(values[i]) for i in range(len(years))}
    return data


def compute_percentage(route, total):
    perc = route / total * 100
    # match formatting in expected answer: one decimal place
    return f"{perc:.1f}%"


def main():
    # Provided markdown table from the scenario description
    table_str = """||2013|2012|
|-|-|-|
|route|31838|31868|
|other main line|6766|6715|
|passing lines and turnouts|3167|3124|
|switching and classification yard lines|9090|9046|
|total miles|50861|50753|"""

    data = parse_table(table_str)

    route_2013 = data['route']['2013']
    total_2013 = data['total miles']['2013']

    answer = compute_percentage(route_2013, total_2013)

    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
