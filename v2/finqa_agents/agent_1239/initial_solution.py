import argparse
import re

TABLE_STR = """
||10/31/2010|10/30/2011|10/28/2012|10/27/2013|10/26/2014|10/25/2015|
|-|-|-|-|-|-|-|
|applied materials|100.00|104.54|90.88|155.43|188.13|150.26|
|s&p 500 index|100.00|108.09|124.52|158.36|185.71|195.37|
|rdg semiconductor composite index|100.00|110.04|104.07|136.15|172.41|170.40|
"""

def extract_sp500_values(table_str: str):
    """Extract the first two yearly index values for the S&P 500 row."""
    pattern = r"\|s&p 500 index\|([0-9.]+)\|([0-9.]+)"
    match = re.search(pattern, table_str, flags=re.IGNORECASE)
    if not match:
        raise ValueError("S&P 500 row not found in the table string.")
    start_val, end_val = map(float, match.groups())
    return start_val, end_val

def compute_yearly_return(start_val: float, end_val: float) -> float:
    """Return percentage gain between two values, e.g. 108.09 vs 100.00 -> 8.09"""
    return (end_val / start_val - 1) * 100

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    start, end = extract_sp500_values(TABLE_STR)
    ret = compute_yearly_return(start, end)
    # Round to one decimal as shown in the expected answer (8.1%)
    answer = f"{ret:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()