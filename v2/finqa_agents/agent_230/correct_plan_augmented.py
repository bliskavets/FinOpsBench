import argparse
from tools_augmented import (
    list_oci_components,
    get_max_amount_for_component,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the greatest annual amount (in millions) of cumulative foreign currency translation using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File to write the numeric answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Discover available OCI components in the database.
    # ------------------------------------------------------------------
    components = list_oci_components()

    # The component we care about (derived from the scenario wording)
    target_component = "cumulative_foreign_currency_translation"

    if target_component not in components:
        raise RuntimeError(
            f"Expected component '{target_component}' not found in database components list: {components}"
        )

    # ------------------------------------------------------------------
    # Step-2: Obtain the maximum (amount, year) tuple for that component.
    # ------------------------------------------------------------------
    max_tuple = get_max_amount_for_component(target_component)
    if max_tuple is None:
        raise RuntimeError("No amounts found for the target OCI component – database inconsistency.")

    max_amount, max_year = max_tuple  # we only need the amount for the answer

    # ------------------------------------------------------------------
    # Step-3: Persist the result as a plain str for autograding.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(max_amount))


if __name__ == "__main__":
    main()