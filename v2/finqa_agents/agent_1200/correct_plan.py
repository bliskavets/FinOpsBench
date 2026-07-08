import argparse
from tools import (
    list_acquisition_targets,
    get_acquisition_total_assets,
    get_acquisition_total_liabilities,
)


def find_target_name(canonical_name: str) -> str:
    """Return the exact target name from the DB that matches *canonical_name*.

    The helper performs a case–insensitive search over all target names that
    appear in the synthetic database.  If the desired name cannot be found it
    raises a ValueError.
    """
    canonical_lower = canonical_name.lower()
    for name in list_acquisition_targets():
        if name.lower() == canonical_lower:
            return name  # return the DB spelling so downstream calls succeed
    raise ValueError(f"Company '{canonical_name}' not found in acquisitions list")


def compute_leverage_ratio(target_name: str) -> float:
    """Compute the debt-to-assets leverage ratio for *target_name* rounded to 3-decimals."""
    total_assets = get_acquisition_total_assets(target_name)
    total_liabilities = get_acquisition_total_liabilities(target_name)

    if total_assets is None or total_liabilities is None:
        raise ValueError(f"Incomplete financial data for acquisition target '{target_name}'.")
    if total_assets == 0:
        raise ZeroDivisionError("Total assets cannot be zero when computing leverage ratio.")

    return round(total_liabilities / total_assets, 3)


def main():
    parser = argparse.ArgumentParser(description="Compute ElderTrust leverage ratio using tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # Step 1: identify the exact spelling of the ElderTrust target in the DB.
    target_name = find_target_name("ElderTrust")

    # Step 2: compute leverage (debt-to-assets) ratio.
    leverage_ratio = compute_leverage_ratio(target_name)

    # Step 3: write the result.
    with open(args.output, "w") as fout:
        fout.write(str(leverage_ratio))


if __name__ == "__main__":
    main()