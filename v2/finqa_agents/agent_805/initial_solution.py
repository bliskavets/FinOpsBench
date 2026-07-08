import argparse
import re
from statistics import mean

def extract_net_sales(scenario: str):
    """Extract net sales figures for 2011-2013 from the markdown table inside the scenario.
    Returns a dict {year: value_int}
    """
    lines = scenario.splitlines()
    # find the line that starts with |net sales|
    sales_line = None
    for line in lines:
        if line.strip().lower().startswith("|net sales"):
            sales_line = line
            break
    if not sales_line:
        raise ValueError("Could not locate net sales line in scenario text")

    # split the markdown row by '|' and clean
    cells = [c.strip() for c in sales_line.strip('|').split('|')]
    # according to table structure, cells[0] is the label, then 2013, 2012, 2011
    years = [2013, 2012, 2011]
    values = {}
    for year, cell in zip(years, cells[1:]):
        # remove $ , commas and spaces
        cleaned = re.sub(r'[^0-9.]', '', cell)
        if cleaned == '':
            continue
        values[year] = int(float(cleaned))
    return values


def compute_average(values_dict):
    # Ensure we have 2011-2013
    needed_years = [2011, 2012, 2013]
    missing = [y for y in needed_years if y not in values_dict]
    if missing:
        raise ValueError(f"Missing values for years: {missing}")
    avg = mean(values_dict[y] for y in needed_years)
    # As per sample answer, round down to nearest integer (truncate) or round?
    # We will round to nearest integer.
    return int(round(avg))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The scenario text (including the table)
    scenario_text = """
frequency ( aehf ) system , orion , global positioning satellite ( gps ) iii system , geostationary operational environmental satellite r-series ( goes-r ) , and mobile user objective system ( muos ) .
operating profit for our space systems business segment includes our share of earnings for our investment in united launch alliance ( ula ) , which provides expendable launch services to the u.s .
government .
space systems 2019 operating results included the following ( in millions ) : .

----
Table:

||2013|2012|2011|
|-|-|-|-|
|net sales|$ 7958|$ 8347|$ 8161|
|operating profit|1045|1083|1063|
|operating margins|13.1% ( 13.1 % )|13.0% ( 13.0 % )|13.0% ( 13.0 % )|
|backlog at year-end|20500|18100|16000|
----

2013 compared to 2012 space systems 2019 net sales for 2013 decreased $ 389 million , or 5% ( 5 % ) , compared to 2012 .
... (text truncated for brevity in parsing) ...
"""

    sales = extract_net_sales(scenario_text)
    average_sales = compute_average(sales)

    with open(args.output, 'w') as f:
        f.write(str(average_sales))

if __name__ == '__main__':
    main()
