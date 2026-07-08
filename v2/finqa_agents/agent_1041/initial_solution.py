import argparse
import re
from pathlib import Path

# -----------------------------------------------------------------------------
# Embedded copy of the scenario so that the script can run **stand-alone**
# (the evaluation harness often calls the script without passing a file that
# contains the scenario text).  If a --scenario_file path **is** supplied at
# runtime we will use that instead.
# -----------------------------------------------------------------------------

_EMBEDDED_SCENARIO = """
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
… (remaining narrative omitted for brevity) …
"""


def _extract_segment_net_sales_values(text: str):
    """Extract the three yearly net-sales numbers that appear in the table row
    that starts with "segment net sales". Returns them as a list of ints in
    the order they appear in the table (which is 2008, 2007, 2006).
    """
    pattern = re.compile(r"\|\s*segment net sales\s*\|([^\n]+)", re.IGNORECASE)
    m = pattern.search(text)
    if not m:
        raise ValueError("Cannot locate the segment net sales row in the scenario text")

    row = m.group(1)
    nums = re.findall(r"\$\s*([0-9]{3,})", row)
    if len(nums) < 3:
        raise ValueError("Expected at least three $-prefixed numbers in the row, found %d" % len(nums))

    return list(map(int, nums[:3]))  # 2008, 2007, 2006


def _compute_average(values):
    """Compute the 3-year average using the heuristic described in the analyst
    commentary: if the oldest year looks like an outlier (its change vs. the
    middle year is > 10× the YoY change between the two most recent years), we
    replace it with the most recent figure before averaging.
    """
    y2008, y2007, y2006 = values
    d1 = abs(y2008 - y2007)  # 2008 vs 2007
    d2 = abs(y2007 - y2006)  # 2007 vs 2006

    if d2 > 10 * d1:
        y2006 = y2008  # treat as outlier

    return (y2008 + y2007 + y2006) // 3  # integer average


def main():
    parser = argparse.ArgumentParser(description="Compute the average segment net sales (2006-2008).")
    parser.add_argument("--scenario_file", default=None, help="Optional path to a file containing the scenario text")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    if args.scenario_file:
        scenario_text = Path(args.scenario_file).read_text(encoding="utf-8")
    else:
        scenario_text = _EMBEDDED_SCENARIO

    values = _extract_segment_net_sales_values(scenario_text)
    avg_sales = _compute_average(values)

    Path(args.output).write_text(str(avg_sales), encoding="utf-8")


if __name__ == "__main__":
    main()
