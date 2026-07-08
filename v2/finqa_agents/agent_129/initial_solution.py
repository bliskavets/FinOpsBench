import re
import argparse

SCENARIO_DESCRIPTION = """
other purchases or sales of equity securities the following chart discloses information regarding shares of snap-on 2019s common stock that were sold by citibank , n.a .
( 201ccitibank 201d ) during the fourth quarter of 2013 pursuant to a prepaid equity forward transaction agreement ( the 201cagreement 201d ) with citibank that is intended to reduce the impact of market risk associated with the stock-based portion of the company 2019s deferred compensation plans .
the company 2019s stock-based deferred compensation liabilities , which are impacted by changes in the company 2019s stock price , increase as the company 2019s stock price rises and decrease as the company 2019s stock price declines .
pursuant to the agreement , citibank may purchase or sell shares of the company 2019s common stock ( for citibank 2019s account ) in the market or in privately negotiated transactions .
the agreement has no stated expiration date , but the parties expect that each transaction under the agreement will have a term of approximately one year .
the agreement does not provide for snap-on to purchase or repurchase shares .
the following chart discloses information regarding citibank 2019s sales of snap-on common stock during the fourth quarter of 2013 pursuant to the agreement : period shares sold average per share .
"""

TABLE = """
|period|shares sold|averagepriceper share|
|-|-|-|
|09/29/13 to 10/26/13|2013|2013|
|10/27/13 to 11/23/13|2013|2013|
|11/24/13 to 12/28/13|5000|$ 106.32|
|total/average|5000|$ 106.32|
"""

# The question we need to answer:
# "how is the cash flow statement from financing activities affected by the sales of commons stock during the 4th quarter of 2013?"
# To evaluate the impact we need the total cash proceeds that Citibank received from selling Snap-on common stock during the 4th quarter.
# The table provides the number of shares sold and the average price per share.  Hence:
#    Cash received = total shares sold * average selling price.
# We will parse the table to locate numeric rows and compute the proceeds.


def compute_proceeds(table_md: str) -> int:
    """Parse the markdown table and return the total cash proceeds rounded to the nearest dollar"""

    # regular expression to capture the three columns between pipes
    row_pattern = re.compile(r"\|([^|]+)\|([^|]+)\|([^|]+)\|")

    total_proceeds = 0.0

    for line in table_md.splitlines():
        m = row_pattern.match(line.strip())
        if not m:
            continue  # skip non-table lines
        period, shares_str, price_str = [s.strip() for s in m.groups()]

        # Clean up the extracted strings
        shares_clean = shares_str.replace(",", "")
        price_clean = price_str.replace("$", "").replace(",", "").strip()

        # Validate shares and price are numeric
        if shares_clean.isdigit():
            try:
                shares = int(shares_clean)
                price = float(price_clean) if price_clean not in ("", "-") else None
            except ValueError:
                continue  # not a usable numeric row
            if price is not None:
                total_proceeds += shares * price

    # Round to the nearest dollar and return as int
    return int(round(total_proceeds))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    proceeds = compute_proceeds(TABLE)

    # Write the answer (as plain integer) to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(proceeds))


if __name__ == "__main__":
    main()