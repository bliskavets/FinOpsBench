import argparse
import re
import sys


def extract_value(table_text: str, row_name: str) -> float:
    """Extract the 2010 numeric value (first numeric column) for a given row name."""
    pattern = re.compile(rf"\|{re.escape(row_name)}\|([^|]+)\|")
    match = pattern.search(table_text)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in the table.")
    raw_val = match.group(1)
    # remove currency symbols, commas, parentheses, and whitespace
    cleaned = re.sub(r"[^0-9.\-]", "", raw_val)
    if cleaned == "":
        raise ValueError(f"Could not parse numeric value for '{row_name}'. Raw: '{raw_val}'")
    return float(cleaned)


SCENARIO_TABLE = """
|in millions of dollars|2010|2009|2008|% (  % ) change 2010 vs . 2009|% (  % ) change 2009 vs . 2008|
|-|-|-|-|-|-|
|net interest revenue|$ 13831|$ 12995|$ 17136|6% ( 6 % )|( 24 ) % (  % )|
|non-interest revenue|1995|4770|6362|-58 ( 58 )|-25 ( 25 )|
|total revenues net of interest expense|$ 15826|$ 17765|$ 23498|( 11 ) % (  % )|( 24 ) % (  % )|
|total operating expenses|$ 8064|$ 9799|$ 14238|( 18 ) % (  % )|( 31 ) % (  % )|
|net credit losses|$ 17040|$ 19185|$ 13111|( 11 ) % (  % )|46% ( 46 % )|
|credit reserve build ( release )|-1771 ( 1771 )|5799|8573|nm|-32 ( 32 )|
|provision for benefits and claims|775|1054|1192|-26 ( 26 )|-12 ( 12 )|
|provision for unfunded lending commitments|2014|2014|2014|2014|2014|
|provisions for credit losses and for benefits and claims|$ 16044|$ 26038|$ 22876|( 38 ) % (  % )|14% ( 14 % )|
|( loss ) from continuing operations before taxes|$ -8282 ( 8282 )|$ -18072 ( 18072 )|$ -13616 ( 13616 )|54% ( 54 % )|( 33 ) % (  % )|
|benefits for income taxes|-3289 ( 3289 )|-7656 ( 7656 )|-5259 ( 5259 )|57|-46 ( 46 )|
|( loss ) from continuing operations|$ -4993 ( 4993 )|$ -10416 ( 10416 )|$ -8357 ( 8357 )|52% ( 52 % )|( 25 ) % (  % )|
|net income attributable to noncontrolling interests|8|33|12|-76 ( 76 )|nm|
|net ( loss )|$ -5001 ( 5001 )|$ -10449 ( 10449 )|$ -8369 ( 8369 )|52% ( 52 % )|( 25 ) % (  % )|
|average assets ( in billions of dollars )|$ 324|$ 351|$ 420|( 8 ) % (  % )|-16 ( 16 )|
|net credit losses as a percentage of average loans|6.20% ( 6.20 % )|6.38% ( 6.38 % )|3.80% ( 3.80 % )|||"""


def compute_percentage():
    net_interest = extract_value(SCENARIO_TABLE, "net interest revenue")
    total_revenue_net = extract_value(SCENARIO_TABLE, "total revenues net of interest expense")
    if total_revenue_net == 0:
        raise ZeroDivisionError("Total revenue net of interest expense for 2010 is zero. Cannot compute percentage.")
    percentage = net_interest / total_revenue_net * 100
    # Round to the nearest whole number per typical financial reporting conventions
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    answer = compute_percentage()

    # Write answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
