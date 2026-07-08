import argparse

from tools_augmented import (
    list_cta_components_for_year,
    get_yearly_component_total,
    compare_absolute,
    bool_to_yes_no,
)


TRANSLATION_KEYWORDS = {"translation_adj", "foreign_translation", "fcta"}
TAX_EFFECT_KEYWORDS = {"tax_effect", "income_tax", "tax_translation"}


def _find_component(component_list, accepted_aliases):
    """Given a list of component codes coming from the database and a set of
    accepted aliases, return the first match found.  Raises if no match.
    This indirection mimics the sort of fuzzy lookup an autonomous agent would
    need to perform and adds an extra hop to the solution path.
    """
    for comp in component_list:
        if comp in accepted_aliases:
            return comp
    raise RuntimeError("Required component not present in DB – data generation bug?")


def main():
    parser = argparse.ArgumentParser(
        description="Determine if 2011 CTA impact exceeded tax effect (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File to store the final answer")
    args = parser.parse_args()

    fiscal_year = 2011

    # ------------------------------------------------------------------
    # Step 1 – discover which component codes exist for 2011 so that we do
    #          not rely on hard-coding the exact strings used in the DB.  This
    #          is an additional hop compared to the minimal solution.
    # ------------------------------------------------------------------
    available_components = list_cta_components_for_year(fiscal_year)

    # Identify the canonical component names for translation adjustment and tax.
    translation_component = _find_component(available_components, TRANSLATION_KEYWORDS)
    tax_component = _find_component(available_components, TAX_EFFECT_KEYWORDS)

    # ------------------------------------------------------------------
    # Step 2 – aggregate quarterly data into yearly totals for each component.
    # ------------------------------------------------------------------
    total_translation = get_yearly_component_total(fiscal_year, translation_component)
    total_tax = get_yearly_component_total(fiscal_year, tax_component)

    # ------------------------------------------------------------------
    # Step 3 – compare absolute magnitudes.
    # ------------------------------------------------------------------
    is_greater = compare_absolute(total_translation, total_tax)

    # ------------------------------------------------------------------
    # Step 4 – map Boolean to the required yes/no literal and persist.
    # ------------------------------------------------------------------
    answer = bool_to_yes_no(is_greater)

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()