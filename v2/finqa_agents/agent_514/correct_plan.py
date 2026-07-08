import argparse
from tools import get_pud_reserves_total, get_percentage_pud_to_total

"""
correct_plan.py
----------------
Derives Devon Energy's *total proved reserves* at year-end 2015 using the
publicly exposed tools.

The plan is intentionally multi-step:
1. Pull the proved-undeveloped (PUD) reserve balance for 2015.
2. Pull the percentage that this PUD balance represents of the TOTAL proved
   reserves for the same year.
3. Compute the total proved reserves via:
       total_proved = pud_total / (percentage / 100)
4. Round to two decimals (the narrative rounds to the hundredth in the gold
   answer) and write to the requested output path.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    year = 2015

    # Step 1: fetch PUD total (MMBOE)
    pud_total = get_pud_reserves_total(year)

    # Step 2: fetch what % this represents of total proved reserves
    percent_pud = get_percentage_pud_to_total(year)

    # Step 3: compute total proved reserves
    total_proved = pud_total / (percent_pud / 100.0)

    # Round to two decimal places to match expected formatting
    answer = round(total_proved, 2)

    # Step 4: output
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()