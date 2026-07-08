import argparse
from tools_augmented import list_regions, get_reserve_volume, get_pud_percentage

"""
correct_plan_augmented.py
-------------------------
Derives Devon Energy's *total proved reserves* at year-end 2015 by chaining
calls to the **augmented** toolset.

Multi-hop reasoning path:
1. Discover which regions exist via `list_regions()`.
2. Loop over those regions and pull the *PUD* reserve volume for each region
   with `get_reserve_volume(year, region, "PUD")`, accumulating the company-
   wide PUD total.
3. Retrieve the percentage that this consolidated PUD amount represents of the
   overall TOTAL proved reserves for the same fiscal year using
   `get_pud_percentage(year)`.
4. Compute the TOTAL proved reserves:
        total_proved = pud_total / (pct / 100)
5. Round to two decimal places and write the result to the requested output
   path.

The script purposefully avoids the helper `get_total_pud` so that the reference
solution exercises at least **two** distinct tools (plus arithmetic) before
reaching the final answer.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    year = 2015

    # Step 1: discover regions
    regions = list_regions()

    # Step 2: aggregate PUD across regions
    pud_total = 0.0
    for region in regions:
        try:
            vol = get_reserve_volume(year, region, "PUD")
            pud_total += vol
        except ValueError:
            # Region has no PUD entry for that year – ignore
            continue

    # Step 3: fetch the PUD-to-TOTAL percentage
    pct = get_pud_percentage(year)  # e.g. 17.0

    # Step 4: compute TOTAL proved reserves
    total_proved = pud_total / (pct / 100.0)

    # Round to two decimals (as in the gold answer)
    answer = round(total_proved, 2)

    # Step 5: output
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()