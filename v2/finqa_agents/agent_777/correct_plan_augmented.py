import argparse
from tools_augmented import (
    get_most_reliable_source,
    get_annual_average_price,
    calculate_percentage,
)

def main():
    """Compute the answer using the augmented tool-set and persist it."""
    parser = argparse.ArgumentParser(
        description="Compute natural-gas prices as a percentage of WTI oil prices for 2017 (augmented)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer string will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Identify the most reliable data source in the database.
    # ------------------------------------------------------------------
    best_source = get_most_reliable_source()
    if best_source is None:
        raise RuntimeError("Failed to determine the most reliable price source.")

    # ------------------------------------------------------------------
    # Step-2: Retrieve annual average prices for 2017 from that source.
    # ------------------------------------------------------------------
    wti_2017 = get_annual_average_price("WTI_OIL", 2017, source_name=best_source)
    gas_2017 = get_annual_average_price("NATURAL_GAS", 2017, source_name=best_source)

    if wti_2017 is None or gas_2017 is None:
        raise RuntimeError("Could not fetch required commodity prices from the database.")

    # ------------------------------------------------------------------
    # Step-3: Compute the percentage relationship and format the answer.
    # ------------------------------------------------------------------
    answer = calculate_percentage(gas_2017, wti_2017, decimals=2)

    # ------------------------------------------------------------------
    # Step-4: Persist the answer so that the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
