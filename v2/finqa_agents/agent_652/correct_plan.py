import argparse

# Step 4: correct_plan.py
# -----------------------
# This script shows how an *ideal* agent could combine the abstractions exposed
# in tools.py to obtain the answer to the question:
#     "What is the change in weighted average shares outstanding for diluted
#      net earnings per share between 2005 and 2006, in millions?"
# The agent must:
#   1. Pull the diluted share count for 2005.
#   2. Pull the diluted share count for 2006.
#   3. Calculate the change (2006 – 2005).
#   4. Output the result.
#
# The logic deliberately mirrors how we expect a reasoning-capable model to use
# the available tools.

from tools import retrieve_diluted_shares, calculate_change


def main():
    parser = argparse.ArgumentParser(
        description="Execute the reference plan to compute the requested change."
    )
    parser.add_argument(
        "--output", required=True, help="File in which the final answer will be written."
    )
    args = parser.parse_args()

    # 1. Get diluted shares for the two years of interest
    diluted_2005 = retrieve_diluted_shares(2005)
    diluted_2006 = retrieve_diluted_shares(2006)

    # 2. Compute the change (end – start)
    change = calculate_change(diluted_2005, diluted_2006)

    # The expected answer format is a simple string representation
    answer = str(change)

    # 3. Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
