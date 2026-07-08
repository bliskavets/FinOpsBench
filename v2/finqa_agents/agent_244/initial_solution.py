import argparse
import re

SCENARIO_TEXT = """
item 1b .
unresolved staff comments item 2 .
properties the table below provides a summary of our containerboard mills , the principal products produced and each mill 2019s year-end 2011 annual practical maximum capacity based upon all of our paper machines 2019 production capabilities , as reported to the af&pa : location function capacity ( tons ) counce , tn .
.
.
.
we currently own our four containerboard mills and 44 of our corrugated manufacturing operations ( 37 corrugated plants and seven sheet plants ) .
we also own one warehouse and miscellaneous other property , which includes sales offices and woodlands management offices .
these sales offices and woodlands management offices generally have one to four employees and serve as administrative offices .
pca leases the space for four corrugated plants , 23 sheet plants , six regional design centers , and numerous other distribution centers , warehouses and facilities .
... (text truncated for brevity)
"""

# Mapping of small written numbers to integers for simple conversion
WORD_NUMBERS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}

def extract_number_from_word_or_digit(token: str) -> int:
    """Convert a digit string or a small written number to integer."""
    token = token.lower()
    if token.isdigit():
        return int(token)
    return WORD_NUMBERS.get(token, None)

def compute_total_mills_and_operations(text: str) -> int:
    """Extract the number of containerboard mills and corrugated manufacturing operations
    from the scenario description and return their sum.
    """
    # Find containerboard mills count (could be a digit or word)
    mills_match = re.search(r"own our ([a-zA-Z0-9]+) containerboard mills", text, flags=re.IGNORECASE)
    if not mills_match:
        raise ValueError("Could not find containerboard mills count in text")
    mills_token = mills_match.group(1)
    mills = extract_number_from_word_or_digit(mills_token)
    if mills is None:
        raise ValueError(f"Could not parse mills count: {mills_token}")

    # Find corrugated manufacturing operations count (should be a digit)
    ops_match = re.search(r"and ([0-9]+) of our corrugated manufacturing operations", text, flags=re.IGNORECASE)
    if not ops_match:
        raise ValueError("Could not find corrugated operations count in text")
    operations = int(ops_match.group(1))

    return mills + operations

def main():
    parser = argparse.ArgumentParser(description="Initial solution for computing total mills and operations")
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    total = compute_total_mills_and_operations(SCENARIO_TEXT)

    # Write the answer as a string to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total))

if __name__ == "__main__":
    main()