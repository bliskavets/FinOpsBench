import argparse

from tools_augmented import (
    search_property_types,
    count_included_properties,
    total_included_properties,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save answer")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # Step 1: Locate the exact canonical label for the outpatient
    #          medical category using a fuzzy search utility so that
    #          the logic stays robust even if the DB wording changes
    #          slightly (e.g., "Outpatient Medical", "outpatient medical").
    # --------------------------------------------------------------
    matches = search_property_types("outpatient")
    outpatient_label = None
    for lbl in matches:
        # We want the one that clearly denotes medical facilities.
        if "medical" in lbl.lower():
            outpatient_label = lbl
            break

    if outpatient_label is None:
        raise RuntimeError("Could not find the outpatient medical property type in DB")

    # --------------------------------------------------------------
    # Step 2: Fetch the numerator – how many outpatient-medical
    #          properties are INCLUDED in the 2016 consolidated count.
    # --------------------------------------------------------------
    outpatient_count = count_included_properties(outpatient_label, year=2016)

    # --------------------------------------------------------------
    # Step 3: Fetch the denominator – total included properties for 2016.
    # --------------------------------------------------------------
    total_properties = total_included_properties(year=2016)

    if total_properties == 0:
        raise ZeroDivisionError("Total properties for 2016 is zero; invalid dataset")

    # --------------------------------------------------------------
    # Step 4: Compute the required portion as a percentage (one decimal).
    # --------------------------------------------------------------
    portion_pct = outpatient_count / total_properties * 100.0
    answer = f"{portion_pct:.1f}%"

    # --------------------------------------------------------------
    # Step 5: Persist answer so evaluation harness can read it.
    # --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()