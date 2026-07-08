import argparse
import tools

"""correct_plan.py
Uses the abstraction layer in tools.py to obtain the amounts of commercial
commitments that are reported net of participations, assignments and
syndications for 2007 and 2006, computes their difference (2007 minus 2006)
and writes the result (in billions) to the target file specified by --output.
"""

def main():
    parser = argparse.ArgumentParser(
        description="Compute the change in commercial commitments net of participations between 2007 and 2006"
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Step-1: Identify what years are available (defensive, though we know 2007 & 2006 exist).
    available_years = tools.get_available_years()
    if 2007 not in available_years or 2006 not in available_years:
        raise ValueError("Required years 2007 and 2006 are not present in the database.")

    # Step-2: Use the helper that already implements the necessary arithmetic.
    change_billions = tools.compute_change_in_participations(2007, 2006)

    # Step-3: Persist the answer as a plain string (no extra formatting).
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change_billions))


if __name__ == "__main__":
    main()
