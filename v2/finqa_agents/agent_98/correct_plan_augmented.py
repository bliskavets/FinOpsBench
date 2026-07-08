import argparse

# Import augmented toolset abstractions
from tools_augmented import (
    list_all_obligation_categories,
    get_category_id,
    get_total_for_category_id,
    get_contractual_obligations_total,
)


# -----------------------------------------------------------------------------
# Helper logic – broken into clear, multi-hop steps to mirror how an agent
# might have to reason with the available tools.
# -----------------------------------------------------------------------------

def fetch_operating_leases_amount() -> float:
    """Locate the \"operating leases\" category and return its total amount (in millions)."""

    # 1️⃣ Discover all categories first (pretend we do not know exact spelling)
    categories = list_all_obligation_categories()

    # 2️⃣ Find the one that corresponds to operating leases (case-insensitive match)
    target_name = next(
        (c for c in categories if c.lower().strip() == "operating leases"), None
    )
    if target_name is None:
        raise RuntimeError("Could not locate 'operating leases' in the category list.")

    # 3️⃣ Obtain the internal category id (another hop)
    cat_id = get_category_id(target_name)

    # 4️⃣ Finally fetch the numeric amount
    return get_total_for_category_id(cat_id)


def calculate_operating_leases_percentage() -> str:
    """Return operating-lease obligations as a percentage of total obligations."""

    operating_amount = fetch_operating_leases_amount()  # in millions
    total_obligations = get_contractual_obligations_total()  # in millions

    percentage = (operating_amount / total_obligations) * 100
    return f"{percentage:.1f}%"  # round to single decimal place


# -----------------------------------------------------------------------------
# CLI entry – mirrors the structure expected by the evaluation harness.
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Derive the answer using the augmented toolset.")
    parser.add_argument("--output", required=True, help="Where to write the final answer.")
    args = parser.parse_args()

    answer = calculate_operating_leases_percentage()

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
