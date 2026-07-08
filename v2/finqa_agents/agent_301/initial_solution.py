import argparse
import re

def parse_number(s: str) -> float:
    """Parse a financial string like "$ 308263" or "65759" into float."""
    # Remove dollar signs, commas, parentheses, spaces
    cleaned = s.replace("$", "").replace(",", "").replace("(", "-").replace(")", "").strip()
    # After replacing '(' with '-', a number like '-27996 ' will have a leading '-'
    # For any remaining multiple spaces, split and take first token
    if ' ' in cleaned:
        cleaned = cleaned.split()[0]
    try:
        return float(cleaned)
    except ValueError:
        # If 'na' or similar, return None
        return None

def main(output_path: str):
    # The table copied from the scenario description
    table = """
|december 31 , ( in millions )|december 31 , 2013|december 31 , 2012|2013|2012|
|-|-|-|-|-|
|loans retained|$ 308263|$ 306222|$ 821|$ 1434|
|loans held-for-sale|11290|4406|26|18|
|loans at fair value ( a )|2011|2555|197|265|
|loans 2013 reported|321564|313183|1044|1717|
|derivative receivables|65759|74983|415|239|
|receivables from customers and other ( b )|26744|23648|2014|2014|
|total wholesale credit-related assets|414067|411814|1459|1956|
|lending-related commitments|446232|434814|206|355|
|total wholesale credit exposure|$ 860299|$ 846628|$ 1665|$ 2311|
|credit portfolio management derivatives notional net ( c )|$ -27996 ( 27996 )|$ -27447 ( 27447 )|$ -5 ( 5 )|$ -25 ( 25 )|
|liquid securities and other cash collateral held against derivatives|-14435 ( 14435 )|-15201 ( 15201 )|na|na|
"""

    target_row_label = "loans 2013 reported"
    value_2013 = None
    value_2012 = None

    for line in table.strip().splitlines():
        if not line.startswith('|'):
            continue  # skip any non-table lines
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) < 3:
            continue
        row_label = parts[0].lower()
        if row_label == target_row_label:
            value_2013 = parse_number(parts[1])
            value_2012 = parse_number(parts[2])
            break

    if value_2013 is None or value_2012 is None:
        raise ValueError("Could not locate the required data in the table.")

    percent_change = (value_2013 - value_2012) / value_2012 * 100
    # Round to the nearest whole number as in the reported answer
    answer = f"{round(percent_change)}%"

    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer to')
    args = parser.parse_args()
    main(args.output)