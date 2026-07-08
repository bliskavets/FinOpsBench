import argparse
from tools_augmented import (
    list_statement_types,
    list_reorganization_components,
    get_component_amount_millions,
    get_reorganization_total_millions,
)


def compute_percentage(part: float, total: float) -> str:
    """Return percentage formatted with single decimal place and a % sign."""
    if total == 0 or part is None or total is None:
        raise ValueError("Invalid amounts supplied for percentage computation")
    pct = round(part / total * 100, 1)
    return f"{pct}%"


def main(output_path: str):
    year = 2013

    # ------------- Hop 1: Discover available statement types -------------
    statements = list_statement_types(year)
    if "reorganization_items" not in statements:
        raise RuntimeError("Expected 'reorganization_items' not present for year 2013")

    # ------------- Hop 2: Inspect reorganisation components --------------
    components = list_reorganization_components(year)
    # (Not strictly needed, but demonstrates a second hop)
    target_keyword = "labor-related deemed"
    if not any(target_keyword in c.lower() for c in components):
        raise RuntimeError("Target component not found in components list")

    # ------------- Hop 3: Retrieve numeric amounts -----------------------
    labor_amount = get_component_amount_millions(year, "reorganization_items", target_keyword)
    total_amount = get_reorganization_total_millions(year)

    # ------------- Final computation ------------------------------------
    answer = compute_percentage(labor_amount, total_amount)

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()
    main(args.output)
