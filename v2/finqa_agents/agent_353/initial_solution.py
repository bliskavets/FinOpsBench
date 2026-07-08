import argparse
import re

SCENARIO_DESCRIPTION = """
table of contents the following performance graph is not 201csoliciting material , 201d is not deemed filed with the sec , and is not to be incorporated by reference into any of valero 2019s filings under the securities act of 1933 or the securities exchange act of 1934 , as amended , respectively .
this performance graph and the related textual information are based on historical data and are not indicative of future performance .
the following line graph compares the cumulative total return 1 on an investment in our common stock against the cumulative total return of the s&p 500 composite index and an index of peer companies ( that we selected ) for the five-year period commencing december 31 , 2007 and ending december 31 , 2012 .
our peer group consists of the following ten companies : alon usa energy , inc. ; bp plc ( bp ) ; cvr energy , inc. ; hess corporation ; hollyfrontier corporation ; marathon petroleum corporation ; phillips 66 ( psx ) ; royal dutch shell plc ( rds ) ; tesoro corporation ; and western refining , inc .
our peer group previously included chevron corporation ( cvx ) and exxon mobil corporation ( xom ) but they were replaced with bp , psx , and rds .
in 2012 , psx became an independent downstream energy company and was added to our peer group .
cvx and xom were replaced with bp and rds as they were viewed as having operations that more closely aligned with our core businesses .
comparison of 5 year cumulative total return1 among valero energy corporation , the s&p 500 index , old peer group , and new peer group .

----
Table:

||12/2007|12/2008|12/2009|12/2010|12/2011|12/2012|
|-|-|-|-|-|-|-|
|valero common stock|$ 100.00|$ 31.45|$ 25.09|$ 35.01|$ 32.26|$ 53.61|
|s&p 500|100.00|63.00|79.67|91.67|93.61|108.59|
|old peer group|100.00|80.98|76.54|88.41|104.33|111.11|
|new peer group|100.00|66.27|86.87|72.84|74.70|76.89|
----

____________ 1 assumes that an investment in valero common stock and each index was $ 100 on december 31 , 2007 .
201ccumulative total return 201d is based on share price appreciation plus reinvestment of dividends from december 31 , 2007 through december 31 , 2012. .
"""


def extract_sp500_values(description: str):
    """Parse the scenario description and extract the S&P 500 values for 12/2007 and 12/2012."""
    lines = description.splitlines()
    target_line = None
    for line in lines:
        if line.lower().startswith("|s&p 500"):
            target_line = line
            break
    if target_line is None:
        raise ValueError("S&P 500 row not found in description")

    # Split by '|' and strip whitespace
    parts = [p.strip() for p in target_line.strip().split('|') if p.strip()]
    # parts[0] should be 's&p 500'
    if parts[0].lower() != 's&p 500':
        raise ValueError("Unexpected format for S&P 500 row")
    # After the label, we expect six numeric values for the six dates
    numeric_values = []
    for val in parts[1:]:
        # Remove any leading $ and spaces
        val_clean = val.replace('$', '').replace(',', '').strip()
        # Sometimes there is a space between $ and number (not for S&P row, but be robust)
        numeric_match = re.search(r"[0-9]+\.?[0-9]*", val_clean)
        if numeric_match:
            numeric_values.append(float(numeric_match.group()))
        else:
            raise ValueError(f"Could not parse numeric value from '{val}'")

    if len(numeric_values) < 6:
        raise ValueError("Not enough numeric values for S&P 500 row")

    value_2007 = numeric_values[0]  # 12/2007
    value_2012 = numeric_values[5]  # 12/2012
    return value_2007, value_2012


def compute_growth_percentage(start: float, end: float) -> float:
    """Compute percentage growth between two values."""
    return ((end - start) / start) * 100.0


def main(output_path: str):
    start_val, end_val = extract_sp500_values(SCENARIO_DESCRIPTION)
    growth = compute_growth_percentage(start_val, end_val)
    # Round to 2 decimal places to match formatting in the question/answer
    answer_str = f"{growth:.2f}%"
    with open(output_path, 'w') as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute S&P 500 growth from scenario description")
    parser.add_argument("--output", required=True, help="Output file path")
    args = parser.parse_args()
    main(args.output)
