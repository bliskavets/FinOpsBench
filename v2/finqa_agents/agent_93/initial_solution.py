import argparse
import re

# Embedded scenario description and table as provided. In a real environment, this could be read from a file or other source.
SCENARIO = """
products and software , as well as ongoing investment in next-generation technologies , partially offset by savings from cost-reduction initiatives .
reorganization of business charges increased due to employee severance costs and expenses related to the exit of a facility .
sg&a expenses decreased , primarily due to lower marketing expenses and savings from cost-reduction initiatives , partially offset by increased expenditures on information technology upgrades .
as a percentage of net sales in 2007 as compared to 2006 , gross margin and operating margin decreased , and sg&a expenses and r&d expenditures increased .
the segment 2019s backlog was $ 647 million at december 31 , 2007 , compared to $ 1.4 billion at december 31 , 2006 .
this decrease in backlog was primarily due to a decline in customer demand driven by the segment 2019s limited product portfolio .
the segment shipped 159.1 million units in 2007 , a 27% ( 27 % ) decrease compared to shipments of 217.4 million units in 2006 .
the overall decrease reflects decreased unit shipments of products for all technologies .
for the full year 2007 , unit shipments : ( i ) decreased substantially in asia and emea , ( ii ) decreased in north america , and ( iii ) increased in latin america .
although unit shipments by the segment decreased in 2007 , total unit shipments in the worldwide handset market increased by approximately 16% ( 16 % ) .
the segment estimates its worldwide market share was approximately 14% ( 14 % ) for the full year 2007 , a decrease of approximately 8 percentage points versus full year 2006 .
in 2007 , asp decreased approximately 9% ( 9 % ) compared to 2006 .
the overall decrease in asp was driven primarily by changes in the product-tier and geographic mix of sales .
by comparison , asp decreased approximately 11% ( 11 % ) in 2006 and 10% ( 10 % ) in 2005 .
the segment has several large customers located throughout the world .
in 2007 , aggregate net sales to the segment 2019s five largest customers accounted for approximately 42% ( 42 % ) of the segment 2019s net sales .
besides selling directly to carriers and operators , the segment also sells products through a variety of third-party distributors and retailers , which account for approximately 33% ( 33 % ) of the segment 2019s net sales .
the largest of these distributors was brightstar corporation .
although the u.s .
market continued to be the segment 2019s largest individual market , many of our customers , and more than 54% ( 54 % ) of our segment 2019s 2007 net sales , were outside the u.s .
the largest of these international markets were brazil , china and mexico .
home and networks mobility segment the home and networks mobility segment designs , manufactures , sells , installs and services : ( i ) digital video , internet protocol video and broadcast network interactive set-tops , end-to-end video delivery systems , broadband access infrastructure platforms , and associated data and voice customer premise equipment to cable television and telecom service providers ( collectively , referred to as the 201chome business 201d ) , and ( ii ) wireless access systems , including cellular infrastructure systems and wireless broadband systems , to wireless service providers ( collectively , referred to as the 201cnetwork business 201d ) .
in 2008 , the segment 2019s net sales represented 33% ( 33 % ) of the company 2019s consolidated net sales , compared to 27% ( 27 % ) in 2007 and 21% ( 21 % ) in 2006 .
( dollars in millions ) 2008 2007 2006 2008 20142007 2007 20142006 years ended december 31 percent change .

----
Table:

|( dollars in millions )|years ended december 31 2008|years ended december 31 2007|years ended december 31 2006|years ended december 31 2008 20142007|2007 20142006|
|-|-|-|-|-|-|
|segment net sales|$ 10086|$ 10014|$ 9164|1% ( 1 % )|9% ( 9 % )|
|operating earnings|918|709|787|29% ( 29 % )|( 10 ) % (  % )|
----

segment results 20142008 compared to 2007 in 2008 , the segment 2019s net sales increased 1% ( 1 % ) to $ 10.1 billion , compared to $ 10.0 billion in 2007 .
"""


def extract_segment_net_sales_2008(text: str) -> int:
    """Extract the 2008 segment net sales value (in millions) from the table.
    We look for a pattern like '|segment net sales|$ 10086|' and capture the number.
    Returns the integer value 10086 in this example.
    """
    # Use regex to find a dollar sign followed by number within the segment net sales row for 2008
    match = re.search(r"segment net sales\|\$\s*([0-9,]+)", text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find 2008 segment net sales in the provided text.")
    # Remove any commas and convert to int
    value = int(match.group(1).replace(",", ""))
    return value


def extract_five_largest_customers_share(text: str) -> float:
    """Extract the percentage (as a fractional value) of net sales accounted for by the
    five largest customers. The scenario phrase is expected to contain something like
    'five largest customers accounted for approximately 42% ( 42 % )'.
    We capture the first integer before the percent sign.
    """
    match = re.search(r"five largest customers[^\n\r]*?([0-9]{1,3})\s*%", text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find share percentage of the five largest customers.")
    percentage_int = int(match.group(1))
    return percentage_int / 100.0


def compute_sales_to_five_largest(net_sales: int, share: float) -> int:
    """Given total net sales (in millions) and share (fraction), compute the sales
    accounted for by the five largest customers, rounded to the nearest million.
    """
    return round(net_sales * share)


def main(output_path: str):
    # Step 1: extract data from the scenario text
    net_sales_2008 = extract_segment_net_sales_2008(SCENARIO)
    share_five_largest = extract_five_largest_customers_share(SCENARIO)

    # Step 2: compute the amount attributable to the five largest customers
    amount = compute_sales_to_five_largest(net_sales_2008, share_five_largest)

    # Step 3: format the answer as requested
    answer = f"$ {amount} million"

    # Write to the specified output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer for the financial question.")
    parser.add_argument("--output", required=True, help="Path to the output file to write the answer.")
    args = parser.parse_args()
    main(args.output)
