import argparse
from typing import List

# Import the previously defined tools
from tools import list_all_property_types, get_pct_noi_by_property_type

"""
correct_plan.py
----------------
This script demonstrates—step-by-step—how an agent could reliably obtain the
answer using only the abstractions exposed in tools.py.

High-level algorithm:
1. Retrieve the list of all property types so that the code does **not** hard-code
   the exact spelling of "outpatient medical".  This simulates discovery.
2. Identify the entry that refers to the outpatient medical category.  We do a
   case-insensitive substring match on the word "outpatient" so the plan is
   robust to small wording variations (e.g. "out-patient medical").
3. Once the target category is known, call `get_pct_noi_by_property_type()` to
   obtain its share of total NOI.
4. Emit the value (e.g. "17.2%") to the requested output file.
"""

def find_outpatient_property_type(property_types: List[str]) -> str:
    """Return the element that designates outpatient medical among all property
    types.  Raises ValueError if none matches.
    """
    for pt in property_types:
        if "outpatient" in pt.lower():
            return pt
    raise ValueError("Could not locate an outpatient medical property type in the list provided by the tools.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: discover all available property categories
    property_types = list_all_property_types()

    # Step 2: locate the outpatient medical entry
    outpatient_pt = find_outpatient_property_type(property_types)

    # Step 3: look up its NOI percentage
    outpatient_pct = get_pct_noi_by_property_type(outpatient_pt)

    # Step 4: write the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(outpatient_pct)

    # For convenience when running interactively, also print to stdout
    print(outpatient_pct)


if __name__ == "__main__":
    main()