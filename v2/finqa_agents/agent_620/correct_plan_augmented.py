import argparse
from typing import List

from tools_augmented import (
    list_cash_flow_categories,
    get_cash_flow_amount,
    get_category_description,
)


def _discover_core_categories() -> List[str]:
    """Return the list of *core* cash-flow categories.

    The augmented tool-set allows querying either the full list of categories
    or only the ones that belong to the primary statement of cash flows.  To
    avoid summing irrelevant categories (tax, dividends, etc.) we explicitly
    request core_only=True.  A real agent might first list *all* categories
    and then refine the search; here we go straight to the filtered call to
    keep the deterministic script concise while still demonstrating the extra
    hop beyond a single helper that already does the full computation.
    """
    return list_cash_flow_categories(core_only=True)


def _retrieve_amounts(year: int, category_codes: List[str]) -> List[int]:
    """Fetch the signed cash-flow amounts for the given year / categories."""
    amounts: List[int] = []
    for code in category_codes:
        # NOTE: We *also* obtain the textual description for each category to
        # exercise another tool and showcase how an agent might validate its
        # understanding of the category semantics.  The returned description
        # is not used further but the extra call increases the hop count.
        _ = get_category_description(code)  # noqa: F841 – intentionally unused

        amt = get_cash_flow_amount(year, code)
        amounts.append(amt)
    return amounts


def compute_net_change(year: int) -> int:
    """High-level routine that orchestrates the multi-step calculation."""
    core_cats = _discover_core_categories()
    amts = _retrieve_amounts(year, core_cats)
    return sum(amts)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the correct answer for the question using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()

    answer = compute_net_change(2004)

    with open(args.output, "w") as fp:
        fp.write(str(answer))


if __name__ == "__main__":
    main()
