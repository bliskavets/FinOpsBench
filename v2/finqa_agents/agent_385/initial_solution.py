import re, json, argparse, sys

def extract_amount(pattern: str, text: str) -> int:
    """Extracts the first integer amount that follows the given pattern inside text."""
    # Look for the line that contains the pattern
    for line in text.splitlines():
        if pattern.lower() in line.lower():
            # Find the first occurrence of a number possibly preceded by a $
            m = re.search(r"[-\$\s]*([\d,]+)", line)
            if m:
                # remove commas and convert to int
                return int(m.group(1).replace(',', ''))
    raise ValueError(f"Could not find amount for pattern '{pattern}'")

SCENARIO_TEXT = """
notes to consolidated financial statements 2014 ( continued ) a reconciliation of the beginning and ending amount of gross unrecognized tax benefits is as follows ( in thousands ) : .

----
Table:

|balance at october 1 2010|$ 19900|
|-|-|
|increases based on positions related to prior years|935|
|increases based on positions related to current year|11334|
|decreases relating to settlements with taxing authorities|2014|
|decreases relating to lapses of applicable statutes of limitations|-33 ( 33 )|
|balance at september 30 2011|$ 32136|
----

... additional narrative omitted for brevity ...
"""

def compute_percentage_change(text: str) -> str:
    start_balance = extract_amount("balance at october 1 2010", text)
    end_balance = extract_amount("balance at september 30 2011", text)

    percentage_change = (end_balance - start_balance) / start_balance * 100
    # Round to one decimal place as shown in the expected answer
    rounded = round(percentage_change, 1)
    return f"{rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=str, required=True, help="Path to the output file")
    args = parser.parse_args()

    answer = compute_percentage_change(SCENARIO_TEXT)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()