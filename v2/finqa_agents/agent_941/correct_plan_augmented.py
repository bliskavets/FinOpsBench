import argparse

# Import augmented toolset abstractions
from tools_augmented import (
    find_product_ids_by_keyword,
    get_yearly_volume,
    compute_difference,
    extract_fractional_component,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Locate the product id for corrugated products.
    # ------------------------------------------------------------------
    product_ids = find_product_ids_by_keyword("corrugated")
    if not product_ids:
        raise RuntimeError("Could not locate the product 'Corrugated Products' in the DB.")

    # If multiple products match the keyword (unlikely, but safe-guard), pick the first.
    corrugated_pid = product_ids[0]

    # ------------------------------------------------------------------
    # 2. Retrieve the yearly volumes for 2004 and 2003.
    # ------------------------------------------------------------------
    vol_2004 = get_yearly_volume(corrugated_pid, 2004)
    vol_2003 = get_yearly_volume(corrugated_pid, 2003)

    if vol_2004 is None or vol_2003 is None:
        raise RuntimeError("Necessary yearly volume data missing from the database.")

    # ------------------------------------------------------------------
    # 3. Compute the absolute difference and then keep only the fractional part.
    # ------------------------------------------------------------------
    raw_diff = compute_difference(vol_2004, vol_2003, decimal_places=2)  # 1.8
    fractional_change = extract_fractional_component(raw_diff, decimal_places=1)  # 0.8

    # ------------------------------------------------------------------
    # 4. Persist answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(fractional_change))


if __name__ == "__main__":
    main()
