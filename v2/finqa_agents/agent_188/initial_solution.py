import argparse, re, json, sys, math, textwrap

def extract_revenues(table_text):
    """Parse the markdown table text to obtain revenue for 2010 and 2009.
    Returns two floats (2010, 2009)."""
    # find line that starts with a pipe then revenue
    for line in table_text.splitlines():
        if line.strip().lower().startswith("|revenue"):
            # Split by pipe and strip spaces
            cells = [c.strip() for c in line.split("|") if c.strip()]
            # cells now: ['revenue', '$ 2111', '$ 1267', '$ 1356']
            # Map to years order 2010, 2009, 2008 by table header order
            rev_2010 = float(re.sub(r"[^0-9.]", "", cells[1]))
            rev_2009 = float(re.sub(r"[^0-9.]", "", cells[2]))
            return rev_2010, rev_2009
    raise ValueError("Revenue row not found")

SCENARIO = textwrap.dedent(
    """
    hr solutions .

    ----
    Table:

    |years ended december 31,|2010|2009|2008|
    |-|-|-|-|
    |revenue|$ 2111|$ 1267|$ 1356|
    |operating income|234|203|208|
    |operating margin|11.1% ( 11.1 % )|16.0% ( 16.0 % )|15.3% ( 15.3 % )|
    ----

    in october 2010 , we completed the acquisition of hewitt , one of the world 2019s leading human resource consulting and outsourcing companies .
    """
)


def compute_percentage_change(new, old):
    if old == 0:
        raise ZeroDivisionError("Old value is zero, cannot compute change")
    change = (new - old) / old * 100
    # Round to one decimal as in the expected answer
    return round(change, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    rev_2010, rev_2009 = extract_revenues(SCENARIO)
    pct_change = compute_percentage_change(rev_2010, rev_2009)
    answer = f"{pct_change}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()