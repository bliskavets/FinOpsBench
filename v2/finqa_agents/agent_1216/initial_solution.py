import argparse
import re
import json

# The scenario description and table as provided (embedded for initial solution)
SCENARIO_TEXT = """
determined that it will primarily be subject to the ietu in future periods , and as such it has recorded tax expense of approximately $ 20 million in 2007 for the deferred tax effects of the new ietu system .
as of december 31 , 2007 , the company had us federal net operating loss carryforwards of approximately $ 206 million which will begin to expire in 2023 .
of this amount , $ 47 million relates to the pre-acquisition period and is subject to limitation .
the remaining $ 159 million is subject to limitation as a result of the change in stock ownership in may 2006 .
this limitation is not expected to have a material impact on utilization of the net operating loss carryforwards .
the company also had foreign net operating loss carryforwards as of december 31 , 2007 of approximately $ 564 million for canada , germany , mexico and other foreign jurisdictions with various expiration dates .
net operating losses in canada have various carryforward periods and began expiring in 2007 .
net operating losses in germany have no expiration date .
net operating losses in mexico have a ten year carryforward period and begin to expire in 2009 .
however , these losses are not available for use under the new ietu tax regulations in mexico .
as the ietu is the primary system upon which the company will be subject to tax in future periods , no deferred tax asset has been reflected in the balance sheet as of december 31 , 2007 for these income tax loss carryforwards .
the company adopted the provisions of fin 48 effective january 1 , 2007 .
fin 48 clarifies the accounting for income taxes by prescribing a minimum recognition threshold a tax benefit is required to meet before being recognized in the financial statements .
fin 48 also provides guidance on derecognition , measurement , classification , interest and penalties , accounting in interim periods , disclosure and transition .
as a result of the implementation of fin 48 , the company increased retained earnings by $ 14 million and decreased goodwill by $ 2 million .
in addition , certain tax liabilities for unrecognized tax benefits , as well as related potential penalties and interest , were reclassified from current liabilities to long-term liabilities .
liabilities for unrecognized tax benefits as of december 31 , 2007 relate to various us and foreign jurisdictions .
a reconciliation of the beginning and ending amount of unrecognized tax benefits is as follows : year ended december 31 , 2007 ( in $ millions ) .

----
Table:

||year ended december 31 2007 ( in $ millions )|
|-|-|
|balance as of january 1 2007|193|
|increases in tax positions for the current year|2|
|increases in tax positions for prior years|28|
|decreases in tax positions of prior years|-21 ( 21 )|
|settlements|-2 ( 2 )|
|balance as of december 31 2007|200|
----

included in the unrecognized tax benefits of $ 200 million as of december 31 , 2007 is $ 56 million of tax benefits that , if recognized , would reduce the company 2019s effective tax rate .
"""

def extract_balance(text: str, label: str) -> float:
    """Extract the numeric value that follows a specific label in the table."""
    # Build a regex pattern that matches the label followed by a pipe and a number
    # We purposely make the label regex flexible with spaces
    pattern = rf"\|{re.escape(label)}\|([^|]+)\|"
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find value for '{label}'.")
    # Clean the captured value, remove parentheses and any non-digit/decimal/negative chars
    raw_value = match.group(1)
    # There could be annotations like "-21 ( 21 )" or "200"; take the first numeric part
    value_match = re.search(r"-?\d+\.?\d*", raw_value)
    if not value_match:
        raise ValueError(f"Could not parse numeric part from '{raw_value}'.")
    return float(value_match.group(0))


def calculate_percentage_change(start_value: float, end_value: float) -> float:
    """Compute percentage change between two values."""
    if start_value == 0:
        raise ZeroDivisionError("Start value is zero, cannot compute percentage change.")
    return ((end_value - start_value) / start_value) * 100


def main(output_path: str):
    # Extract balances
    start_balance = extract_balance(SCENARIO_TEXT, "balance as of january 1 2007")
    end_balance = extract_balance(SCENARIO_TEXT, "balance as of december 31 2007")

    percent_change = calculate_percentage_change(start_balance, end_balance)

    # We want a single number with one decimal (per expected answer format 3.6%)
    answer_str = f"{percent_change:.1f}%"

    # Write the answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for percentage change calculation.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    main(args.output)
