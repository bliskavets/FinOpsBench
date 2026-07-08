import argparse
from tools_augmented import (
    search_instruments,
    get_instrument_id,
    get_carrying_value,
    compute_percentage_difference,
)


TARGET_KEY_PHRASE = "long-term debt excluding current portion"


def locate_precise_instrument_name() -> str:
    """Use the discovery tool to find the exact canonical name of the instrument."""
    # Step 1: probe the catalogue with a shorter keyword to obtain candidates
    candidates = search_instruments("long-term debt")
    # Step 2: pick the one that fully matches the target key phrase
    for name in candidates:
        if TARGET_KEY_PHRASE in name:
            return name
    raise RuntimeError("Failed to locate the desired instrument in DB via search tool.")


def main(output_file: str):
    # ------------------------------------------------------------------
    # 1) Identify the instrument
    # ------------------------------------------------------------------
    canonical_name = locate_precise_instrument_name()
    instrument_id = get_instrument_id(canonical_name)

    # ------------------------------------------------------------------
    # 2) Retrieve the required carrying values (2011 & 2012)
    # ------------------------------------------------------------------
    carrying_2011 = get_carrying_value(instrument_id, 2011)
    carrying_2012 = get_carrying_value(instrument_id, 2012)

    # ------------------------------------------------------------------
    # 3) Compute the percentage difference
    # ------------------------------------------------------------------
    pct_change = compute_percentage_difference(carrying_2012, carrying_2011)

    # Format to two decimal places followed by a percent sign
    answer = f"{pct_change:.2f}%"

    # Persist the answer for the evaluation harness
    with open(output_file, "w") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    main(args.output)
