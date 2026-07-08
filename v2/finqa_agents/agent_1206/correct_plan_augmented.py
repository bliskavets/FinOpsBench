import argparse

from tools_augmented import (
    list_years_with_fx_data,
    list_fx_categories,
    get_fx_amount,
    compute_change,
)


def _select_relevant_category(company: str, year: int) -> str:
    """Return which FX category should be used for the core gain/loss figure.

    Heuristic: if the standard "direct" category is present we pick it; otherwise
    we fall back to the first alphabetical category (deterministic).
    """
    categories = list_fx_categories(company, year)
    if "direct" in [c.lower() for c in categories]:
        return "direct"
    # Fallback (should not happen for AES Corp but keeps code generic)
    return sorted(categories)[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    company = "AES Corporation"

    # Step 1 – verify that both target years are available for the *direct* category
    available_years = list_years_with_fx_data(company, category="direct")
    if not {2014, 2015}.issubset(set(available_years)):
        raise RuntimeError("Required FX data for 2014 and 2015 is missing for AES Corporation (direct category).")

    # Step 2 – confirm the relevant category (robustness)
    category_2014 = _select_relevant_category(company, 2014)
    category_2015 = _select_relevant_category(company, 2015)

    # Step 3 – retrieve FX amounts (in millions)
    fx_2014 = get_fx_amount(company, 2014, category=category_2014)
    fx_2015 = get_fx_amount(company, 2015, category=category_2015)

    # Step 4 – compute the change (2015 – 2014)
    change_millions = compute_change(fx_2014, fx_2015)

    # Persist the answer
    with open(args.output, "w") as f:
        f.write(str(change_millions))


if __name__ == "__main__":
    main()