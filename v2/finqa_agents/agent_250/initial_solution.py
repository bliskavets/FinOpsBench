import re
import argparse

SCENARIO = """
entergy texas , inc .
management's financial discussion and analysis net revenue 2008 compared to 2007 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges .
following is an analysis of the change in net revenue comparing 2008 to 2007 .
amount ( in millions ) .

----
Table:

||amount ( in millions )|
|-|-|
|2007 net revenue|$ 442.3|
|volume/weather|-4.6 ( 4.6 )|
|reserve equalization|-3.3 ( 3.3 )|
|securitization transition charge|9.1|
|fuel recovery|7.5|
|other|-10.1 ( 10.1 )|
|2008 net revenue|$ 440.9|
----

"""

def extract_value(label: str, text: str) -> float:
    """Extract the numeric value that follows a given label in the markdown-like table"""
    # build regex: a pipe, optional spaces, label, optional spaces, pipe, then $ or minus maybe.
    # We'll tolerate case differences and extra spaces.
    pattern = re.compile(rf"\|\s*{re.escape(label)}\s*\|\s*\$?\s*([\d\.\-]+)", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError(f"Could not find value for {label}")
    return float(match.group(1))


def compute_net_change(text: str) -> float:
    value_2007 = extract_value("2007 net revenue", text)
    value_2008 = extract_value("2008 net revenue", text)
    return round(value_2008 - value_2007, 1)  # one decimal as in table


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    net_change = compute_net_change(SCENARIO)

    # Write result as string
    with open(args.output, "w") as f:
        f.write(str(net_change))

if __name__ == "__main__":
    main()