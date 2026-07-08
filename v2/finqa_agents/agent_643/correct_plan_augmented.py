import argparse

from tools_augmented import (
    list_components,
    get_component_value,
    compute_difference,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute aggregate change in ending balance of gross unrecognized tax benefits between 2012 and 2011 (augmented environment)."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # -------------------------------------------------------------
    # Step-1: Discover available components and make sure the target
    #         metric ('ending_balance') exists.  This simulates an
    #         agent that first explores the schema before drilling
    #         into specific figures.  This step is not strictly
    #         required mathematically, yet it enforces a multi-hop
    #         interaction with the exposed tool set.
    # -------------------------------------------------------------
    components = list_components()
    if "ending_balance" not in components:
        raise RuntimeError("The expected component 'ending_balance' is not available in DB; cannot proceed.")

    # -------------------------------------------------------------
    # Step-2: Fetch the ending balance for each of the two years.
    # -------------------------------------------------------------
    ending_2012 = get_component_value(2012, "ending_balance")
    ending_2011 = get_component_value(2011, "ending_balance")

    # -------------------------------------------------------------
    # Step-3: Compute the aggregate change (2012 − 2011) using the
    #         arithmetic helper tool.
    # -------------------------------------------------------------
    change = compute_difference(ending_2012, ending_2011)

    # -------------------------------------------------------------
    # Step-4: Persist the answer as required (plain integer string).
    # -------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(int(change)))


if __name__ == "__main__":
    main()
