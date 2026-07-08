import argparse

from tools_augmented import (
    find_acquisition_ids_by_target,
    get_allocation_amount_thousands,
    get_total_consideration_thousands,
    sum_amounts,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Deterministic plan using augmented toolset to answer the Synopsys–SpringSoft question.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # STEP-1  Locate the acquisition record for the target company.
    # --------------------------------------------------------------
    acq_ids = find_acquisition_ids_by_target("SpringSoft")
    if not acq_ids:
        raise RuntimeError("No acquisition found for target 'SpringSoft'.")
    # There should be exactly one, but we defensively take the first.
    acq_id = acq_ids[0]

    # --------------------------------------------------------------
    # STEP-2  Pull the individual allocation figures we care about.
    # --------------------------------------------------------------
    goodwill_amt = get_allocation_amount_thousands(acq_id, "goodwill")
    intangibles_amt = get_allocation_amount_thousands(
        acq_id, "identifiable_intangibles_assets_acquired"
    )

    # Combine them to form the numerator.
    numerator = sum_amounts([goodwill_amt, intangibles_amt])

    # --------------------------------------------------------------
    # STEP-3  Obtain the denominator: total purchase consideration.
    # --------------------------------------------------------------
    denominator = get_total_consideration_thousands(acq_id)

    # --------------------------------------------------------------
    # STEP-4  Compute the percentage (rounded) and persist the answer.
    # --------------------------------------------------------------
    answer = calculate_percentage(numerator, denominator)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
