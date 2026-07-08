import argparse

# Import the *augmented* tools (built on top of the more complex DB schema)
from tools_augmented import (
    resolve_instrument_id,
    get_carrying_amount,
    get_fair_value,
    compute_unrealized_gain,
)


def main():
    parser = argparse.ArgumentParser(description="Compute unrealised gain on hedges of long-term debt for 2006 using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  Resolve the natural-language alias to the canonical id
    # ------------------------------------------------------------------
    # We purposely use a *non-canonical* alias ("lt debt") to demonstrate
    # that the resolver tool must map aliases → instrument_id.
    instrument_alias = "lt debt"
    instrument_id = resolve_instrument_id(instrument_alias)

    # ------------------------------------------------------------------
    # Step-2  Fetch the carrying amount for 2006
    # ------------------------------------------------------------------
    carrying_2006 = get_carrying_amount(instrument_id, 2006)

    # ------------------------------------------------------------------
    # Step-3  Fetch the fair value for 2006
    # ------------------------------------------------------------------
    fair_value_2006 = get_fair_value(instrument_id, 2006)

    # ------------------------------------------------------------------
    # Step-4  Compute the unrealised gain (rounded to 1 decimal place)
    # ------------------------------------------------------------------
    unrealised_gain = compute_unrealized_gain(fair_value_2006, carrying_2006)

    # Write the numeric answer as a string
    with open(args.output, "w") as fout:
        fout.write(str(unrealised_gain))


if __name__ == "__main__":
    main()