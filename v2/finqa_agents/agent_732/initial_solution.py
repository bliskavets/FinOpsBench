import argparse, re, sys, json, textwrap

description = textwrap.dedent("""
we recorded liabilities for certain litigation settlements in prior periods .
total liabilities for litigation settlements changed from december 31 , 2006 , as follows : ( in millions ) .

----
Table:

|balance as of december 31 2006|$ 477|
|-|-|
|provision for litigation settlements ( note 20 )|3|
|interest accretion on u.s . merchant lawsuit|38|
|payments|-114 ( 114 )|
|balance as of december 31 2007|$ 404|
|provision for discover settlement|863|
|provision for american express settlement|1649|
|provision for other litigation settlements|6|
|interest accretion on u.s . merchant lawsuit|33|
|interest accretion on american express settlement|44|
|payments on american express settlement|-300 ( 300 )|
|payments on discover settlement|-863 ( 863 )|
|payment on u.s . merchant lawsuit|-100 ( 100 )|
|other payments and accretion|-1 ( 1 )|
|balance as of december 31 2008|$ 1736|
----

* note that table may not sum due to rounding .
""")


def extract_balance(description: str, year: int) -> int:
    """Extract the balance for a given year from the markdown like table string."""
    pattern = rf"balance as of december 31 {year}[^|]*\|([^|]+)\|"
    match = re.search(pattern, description, re.IGNORECASE)
    if not match:
        raise ValueError(f"Balance for {year} not found")
    raw_val = match.group(1)
    # Remove anything that's not digit or minus sign
    num_str = re.sub(r"[^0-9\-]", "", raw_val)
    if num_str == "":
        raise ValueError(f"Could not parse numeric value for {year}")
    return int(num_str)


def compute_net_change(desc: str, start_year: int, end_year: int) -> int:
    start_balance = extract_balance(desc, start_year)
    end_balance = extract_balance(desc, end_year)
    return end_balance - start_balance


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    net_change_2007 = compute_net_change(description, 2006, 2007)

    # Write answer
    with open(args.output, "w") as f:
        f.write(str(net_change_2007))

if __name__ == "__main__":
    main()
