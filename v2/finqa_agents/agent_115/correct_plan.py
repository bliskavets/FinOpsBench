import argparse

from tools import get_modification_charge_for_year, compute_ratio

def main(output_path: str):
    """Derive the required ratio using the exposed tools and persist it.

    Steps:
    1. Pull the recognised charge for 2005 via the database-backed tool.
    2. Pull the recognised charge for 2004 via the database-backed tool.
    3. Compute their ratio using the helper tool (rounded to two decimals).
    4. Write the ratio as a string to the designated output file.
    """
    charge_2005 = get_modification_charge_for_year(2005)
    charge_2004 = get_modification_charge_for_year(2004)

    ratio = compute_ratio(charge_2005, charge_2004)  # already rounded to 2 decimals

    with open(output_path, "w", encoding="utf-8") as f:
        # Ensure the output has exactly two decimal places as a string
        f.write(f"{ratio:.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ratio of recognised charges for 2005 vs 2004.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()
    main(args.output)
