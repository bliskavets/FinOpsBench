import argparse
from tools import list_facilities_by_ownership, get_square_footage

"""
correct_plan.py

This script demonstrates (for the *non-augmented* environment) how an
external agent would combine the available high-level tools to obtain the
answer to the question:

    "What is the total leased property square footage?"

The reasoning path purposefully requires at least two tool calls (thus, two
hops):

    1. Ask for all facilities whose ownership status is "leased".
    2. For every leased facility, obtain its square footage separately.
    3. Sum the returned figures to reach the final answer.

The script then writes this answer (as a plain integer in string form) to the
file indicated by --output.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1: discover which facilities are leased
    # ------------------------------------------------------------------
    leased_locations = list_facilities_by_ownership("leased")

    # ------------------------------------------------------------------
    # STEP 2: fetch square footage for each leased facility and accumulate
    # ------------------------------------------------------------------
    total_sqft = 0
    for loc in leased_locations:
        sqft = get_square_footage(loc)
        if sqft is None:
            # If for some reason the location is missing, skip it safely.
            continue
        total_sqft += sqft

    # ------------------------------------------------------------------
    # STEP 3: output the final answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(total_sqft))


if __name__ == "__main__":
    main()
