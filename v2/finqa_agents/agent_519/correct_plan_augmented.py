import argparse
import tools_augmented as ta

"""correct_plan_augmented.py
Computes the change in COMMERCIAL commitments **net of participations, assignments
and syndications** between 2007 and 2006 using the *augmented* tool-set.
The steps intentionally mirror a multi-hop reasoning chain an LLM agent is
expected to discover:

1. Discover what years are present.
2. For each of the two target years, obtain the raw commitment amount together
   with its storage unit (millions).
3. Convert both figures to billions so they share the same reporting unit as in
   the human-readable question.
4. Subtract 2006 from 2007 and round to one decimal place – exactly as the
   answer is expressed.
5. Persist the result to the path provided via --output.
"""

def main():
    parser = argparse.ArgumentParser(
        description="Compute change in Commercial net commitments between 2007 and 2006 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Sanity-check that the DB indeed contains the required years.
    # ------------------------------------------------------------------
    years = ta.list_available_years()
    if not {2007, 2006}.issubset(years):
        raise RuntimeError("Database is missing required years 2006 or 2007.")

    # ------------------------------------------------------------------
    # 2. Fetch raw data (comes in millions).
    # ------------------------------------------------------------------
    amt_2007_mil, unit_2007 = ta.get_commitment_amount(2007, "Commercial", "net")
    amt_2006_mil, unit_2006 = ta.get_commitment_amount(2006, "Commercial", "net")

    # ------------------------------------------------------------------
    # 3. Convert both to billions so arithmetic is meaningful.
    # ------------------------------------------------------------------
    amt_2007_bil = ta.convert_amount(amt_2007_mil, from_unit=unit_2007, to_unit="billions")
    amt_2006_bil = ta.convert_amount(amt_2006_mil, from_unit=unit_2006, to_unit="billions")

    # ------------------------------------------------------------------
    # 4. Numeric difference rounded to one decimal.
    # ------------------------------------------------------------------
    change_bil = ta.numeric_difference(amt_2007_bil, amt_2006_bil, precision=1)

    # ------------------------------------------------------------------
    # 5. Persist answer.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change_bil))


if __name__ == "__main__":
    main()
