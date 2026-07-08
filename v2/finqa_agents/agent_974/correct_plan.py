import argparse

from tools import get_total_impact_for_year

"""correct_plan.py
This script represents the *gold* reasoning path an agent is expected to
follow – only using the public tool APIs – to solve the task:

Question: "What was the difference in total impact between 2014 and 2015, in
millions?"

The required information is stored in the synthetic SQLite database created
by `synthetic_db_generator.py`.  The helper layer `tools.py` exposes a safe
interface for retrieving the numbers.

Plan implemented below:
1. Fetch total impact for 2015.
2. Fetch total impact for 2014.
3. Compute the difference (2015 – 2014).
4. Write the numeric result (as a string) to the requested output file.
"""

def compute_difference() -> int:
    impact_2015 = get_total_impact_for_year(2015)
    impact_2014 = get_total_impact_for_year(2014)
    # Difference in millions
    return impact_2015 - impact_2014


def main(output_path: str):
    diff = compute_difference()
    with open(output_path, "w") as f:
        f.write(str(diff))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    main(args.output)
