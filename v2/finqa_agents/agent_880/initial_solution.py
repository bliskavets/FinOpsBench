import argparse
import re

scenario = """
class a ordinary shares of aon plc are , at present , eligible for deposit and clearing within the dtc system .
in connection with the closing of the merger , we entered into arrangements with dtc whereby we agreed to indemnify dtc for any stamp duty and/or sdrt that may be assessed upon it as a result of its service as a depository and clearing agency for our class a ordinary shares .
in addition , we have obtained a ruling from hmrc in respect of the stamp duty and sdrt consequences of the reorganization , and sdrt has been paid in accordance with the terms of this ruling in respect of the deposit of class a ordinary shares with the initial depository .
dtc will generally have discretion to cease to act as a depository and clearing agency for the class a ordinary shares .
if dtc determines at any time that the class a ordinary shares are not eligible for continued deposit and clearance within its facilities , then we believe the class a ordinary shares would not be eligible for continued listing on a u.s .
securities exchange or inclusion in the s&p 500 and trading in the class a ordinary shares would be disrupted .
while we would pursue alternative arrangements to preserve our listing and maintain trading , any such disruption could have a material adverse effect on the trading price of the class a ordinary shares .
item 1b .
unresolved staff comments .
item 2 .
properties .
we have offices in various locations throughout the world .
substantially all of our offices are located in leased premises .
we maintain our corporate headquarters at 8 devonshire square , london , england , where we occupy approximately 225000 square feet of space under an operating lease agreement that expires in 2018 .
we own one building at pallbergweg 2-4 , amsterdam , the netherlands ( 150000 square feet ) .
the following are additional significant leased properties , along with the occupied square footage and expiration .
property : occupied square footage expiration .

----
Table:

|property:|occupiedsquare footage|leaseexpiration dates|
|-|-|-|
|4 overlook point and other locations lincolnshire illinois|1224000|2017 2013 2024|
|2601 research forest drive the woodlands texas|414000|2020|
|dlf city and unitech cyber park gurgaon india|413000|2014 2013 2015|
|200 e . randolph street chicago illinois|396000|2028|
|2300 discovery drive orlando florida|364000|2020|
|199 water street new york new york|319000|2018|
|7201 hewitt associates drive charlotte north carolina|218000|2015|
----

the locations in lincolnshire , illinois , the woodlands , texas , gurgaon , india , orlando , florida , and charlotte , north carolina , each of which were acquired as part of the hewitt acquisition in 2010 , are primarily dedicated to our hr solutions segment .
"""

def extract_table_rows(text: str):
    """Return list of rows where each row is list of column strings from markdown table."""
    inside_table = False
    rows = []
    for line in text.splitlines():
        line = line.strip()
        # Detect start of markdown table lines that begin with '|'
        if line.startswith('|'):
            inside_table = True
            # Ignore separator row like |-|-|-|
            if set(line.replace('|', '').strip()) in ({'-'}, {'-',' '}):
                continue
            # Split keeping text between pipes
            parts = [col.strip() for col in line.strip('|').split('|')]
            rows.append(parts)
        elif inside_table and not line:
            # blank line ends table
            inside_table = False
    return rows

def parse_square_footage(val: str) -> int:
    # remove commas and non-digit characters just in case
    digits = re.sub(r'[^0-9]', '', val)
    return int(digits) if digits else 0

def calculate_expiring_sqft(rows, target_year='2020'):
    total = 0
    for cols in rows[1:]:  # skip header row (index 0)
        if len(cols) < 3:
            continue
        sqft_str = cols[1]
        expirations = cols[2]
        # Split expiration years by whitespace or comma
        years = re.findall(r'\d{4}', expirations)
        if target_year in years:
            total += parse_square_footage(sqft_str)
    return total

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='path to write answer')
    args = parser.parse_args()

    rows = extract_table_rows(scenario)
    total_sqft = calculate_expiring_sqft(rows, '2020')

    answer = str(total_sqft)
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()