import argparse
import re

SCENARIO_TEXT = """
liquidity monitoring and measurement stress testing liquidity stress testing is performed for each of citi 2019s major entities , operating subsidiaries and/or countries .
stress testing and scenario analyses are intended to quantify the potential impact of an adverse liquidity event on the balance sheet and liquidity position , and to identify viable funding alternatives that can be utilized .
these scenarios include assumptions about significant changes in key funding sources , market triggers ( such as credit ratings ) , potential uses of funding and geopolitical and macroeconomic conditions .
these conditions include expected and stressed market conditions as well as company-specific events .
liquidity stress tests are conducted to ascertain potential mismatches between liquidity sources and uses over a variety of time horizons and over different stressed conditions .
liquidity limits are set accordingly .
to monitor the liquidity of an entity , these stress tests and potential mismatches are calculated with varying frequencies , with several tests performed daily .
given the range of potential stresses , citi maintains contingency funding plans on a consolidated basis and for individual entities .
these plans specify a wide range of readily available actions for a variety of adverse market conditions or idiosyncratic stresses .
short-term liquidity measurement : liquidity coverage ratio ( lcr ) in addition to internal liquidity stress metrics that citi has developed for a 30-day stress scenario , citi also monitors its liquidity by reference to the lcr , as calculated pursuant to the u.s .
lcr rules .
generally , the lcr is designed to ensure that banks maintain an adequate level of hqla to meet liquidity needs under an acute 30-day stress scenario .
the lcr is calculated by dividing hqla by estimated net outflows over a stressed 30-day period , with the net outflows determined by applying prescribed outflow factors to various categories of liabilities , such as deposits , unsecured and secured wholesale borrowings , unused lending commitments and derivatives- related exposures , partially offset by inflows from assets maturing within 30 days .
banks are required to calculate an add-on to address potential maturity mismatches between contractual cash outflows and inflows within the 30-day period in determining the total amount of net outflows .
the minimum lcr requirement is 100% ( 100 % ) , effective january 2017 .
pursuant to the federal reserve board 2019s final rule regarding lcr disclosures , effective april 1 , 2017 , citi began to disclose lcr in the prescribed format .

the table below sets forth the components of citi 2019s lcr calculation and hqla in excess of net outflows for the periods indicated : in billions of dollars dec .
31 , sept .
30 , dec .
31 .

----
Table:

|in billions of dollars|dec . 31 2017|sept . 30 2017|dec . 31 2016|
|-|-|-|-|
|hqla|$ 446.4|$ 448.6|$ 403.7|
|net outflows|364.3|365.1|332.5|
|lcr|123% ( 123 % )|123% ( 123 % )|121% ( 121 % )|
|hqla in excess of net outflows|$ 82.1|$ 83.5|$ 71.3|
----
"""


def extract_values(text: str):
    """Extract the Dec 31 2017 and Dec 31 2016 values for
    the row *hqla in excess of net outflows* from the markdown table.

    The function is written to be tolerant to formatting glitches such as
    additional spaces, missing dollar signs, or line-breaks between pipes.
    Returns
        (value_2017, value_2016) as floats.
    """
    # Use DOTALL so the regex can span multiple lines until the newline.
    match = re.search(r"hqla in excess of net outflows\s*\|([^\n]+)", text, re.IGNORECASE)
    if not match:
        raise ValueError("Could not locate the required table row in the scenario text.")

    row_tail = match.group(1)  # everything that comes after the first pipe until newline

    # Now find every numeric value (with optional $ and % and parenthesis).
    # We purposely capture decimals only because the data we care about are decimals.
    numbers = re.findall(r"-?\$?\s*([0-9]+(?:\.[0-9]+)?)", row_tail)
    if len(numbers) < 3:
        raise ValueError("Failed to detect the expected numeric columns in the row: " + row_tail)

    # According to the table, the order is:
    #   Dec 31 2017 | Sept 30 2017 | Dec 31 2016
    value_2017 = float(numbers[0])
    value_2016 = float(numbers[2])
    return value_2017, value_2016


def compute_percentage_increase(new_value: float, old_value: float) -> float:
    """Compute percentage increase from old_value to new_value rounded to one decimal place."""
    increase_pct = (new_value - old_value) / old_value * 100.0
    return round(increase_pct, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage increase of HQLa in excess of net outflows from 2016 to 2017.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be saved")
    args = parser.parse_args()

    val_2017, val_2016 = extract_values(SCENARIO_TEXT)
    pct_increase = compute_percentage_increase(val_2017, val_2016)

    answer_str = f"{pct_increase}%"

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
