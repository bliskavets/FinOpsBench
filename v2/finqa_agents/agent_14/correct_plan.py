import argparse
from pathlib import Path

# Import the helper tools the agent will later rely on
from tools import get_revenue_for_category, list_categories_for_year


def compute_percentage(year: int) -> str:
    """Return the rounded percentage string for the required metric."""
    # ------------------------------------------------------------------
    # 1. Explore the categories available for the requested year so that
    #    the logic mirrors what an agent might do (multi-hop reasoning).
    # ------------------------------------------------------------------
    categories = list_categories_for_year(year)

    # We expect to find both keys below in the returned mapping. Using the
    # exploration step prevents us from hard-coding the assumption that the
    # categories exist and forces a check similar to an agent’s behaviour.
    required_part_key = None
    required_total_key = None
    for name in categories.keys():
        lowered = name.lower()
        if lowered == "debt securities and loans":
            required_part_key = name  # keep original capitalisation
        if lowered == "total net revenues":
            required_total_key = name

    if required_part_key is None or required_total_key is None:
        raise ValueError("Necessary categories not found in database for the given year.")

    # ------------------------------------------------------------------
    # 2. Retrieve the actual figures using the dedicated abstraction tool.
    # ------------------------------------------------------------------
    part_value = get_revenue_for_category(year, required_part_key)
    total_value = get_revenue_for_category(year, required_total_key)

    if total_value == 0:
        raise ZeroDivisionError("Total net revenues is zero – cannot compute percentage.")

    percentage = round((part_value / total_value) * 100)  # nearest whole percent
    return f"{percentage}%"


def main(output_path: Path):
    answer = compute_percentage(2013)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan that solves the finance task using tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(Path(args.output))
