import argparse
from tools import list_available_facility_types, get_facility_count, get_total_facility_count


def identify_liquids_type() -> str:
    """Return the canonical facility_type string that represents liquids terminals.

    We purposely *discover* it at runtime instead of hard-coding the exact
    spelling so that the logic is robust to variations such as
    "Liquids Terminals (a)" or different capitalisation.
    """
    for ftype in list_available_facility_types():
        if "liquid" in ftype.lower():
            return ftype
    raise RuntimeError("No facility type referring to liquids terminals found")


def compute_percentage(liquids: int, total: int) -> str:
    pct = round(liquids / total * 100, 2)
    return f"{pct:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the percent of storage facilities that are liquid terminals using the provided tool layer.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Find the exact DB label for liquids terminals ----------------------
    liquids_label = identify_liquids_type()

    # 2️⃣  Fetch counts via the abstraction layer -----------------------------
    liquids_count = get_facility_count(liquids_label)
    total_count = get_total_facility_count()

    # 3️⃣  Compute percentage --------------------------------------------------
    answer = compute_percentage(liquids_count, total_count)

    # 4️⃣  Persist answer ------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
