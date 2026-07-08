import argparse
from tools_augmented import (
    list_asset_types,
    describe_asset_type,
    get_total_assets_by_year_and_type,
    calculate_percentage_change,
)


def identify_conduit_asset_type() -> str:
    """Return the asset-type code that represents conduit assets.
    We do *not* assume the code; we discover it by reading descriptions.
    """
    for code in list_asset_types():
        desc = describe_asset_type(code).lower()
        if "conduit" in desc:
            return code
    raise RuntimeError("No asset type related to conduits found in DB. Check generator.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # 1. Determine which asset_type code corresponds to conduit assets
    conduit_code = identify_conduit_asset_type()

    # 2. Fetch totals for 2008 (new) and 2007 (old)
    total_2008 = get_total_assets_by_year_and_type(2008, conduit_code)
    total_2007 = get_total_assets_by_year_and_type(2007, conduit_code)

    # 3. Compute percentage change
    answer = calculate_percentage_change(total_2008, total_2007)

    # 4. Persist
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
