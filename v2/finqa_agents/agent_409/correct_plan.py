import argparse
from tools import list_available_categories, get_market_change_value, get_fx_impact_value


def compute_combined_effect(target_category: str) -> int:
    """Return |market_change + fx_impact| for the given category."""
    # we first make sure the category exists (helps catch typos and forces one hop)
    categories = list_available_categories()
    if target_category not in categories:
        raise ValueError(f"Unknown category '{target_category}'. Available: {categories}")

    market_delta = get_market_change_value(target_category)
    fx_delta = get_fx_impact_value(target_category)
    return abs(market_delta + fx_delta)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_combined_effect("asset allocation and balanced")

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()