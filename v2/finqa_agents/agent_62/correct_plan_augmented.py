import argparse
from tools_augmented import (
    list_acquisition_targets,
    list_monetary_components,
    get_component_amount,
    compute_total_purchase_price,
)


# ---------------------------------------------------------------------------
# Internal helper utilities
# ---------------------------------------------------------------------------

def _fuzzy_find_target(name_hint: str = "Sentinelle Medical") -> str:
    """Return the exact target name stored in the DB that corresponds to *name_hint*.

    The function performs a case-insensitive comparison because the wording in
    the narrative portion of a 10-K may not perfectly match the database
    representation.
    """
    for tgt in list_acquisition_targets():
        if tgt.lower() == name_hint.lower():
            return tgt
    raise ValueError(
        f"Unable to find acquisition target matching '{name_hint}'. Did you run the DB generator?"
    )


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the correct acquisition target
    # ------------------------------------------------------------------
    target = _fuzzy_find_target("Sentinelle Medical")

    # ------------------------------------------------------------------
    # 2. Retrieve *all* monetary components for that target so that we can
    #    (a) locate the contingent consideration component, and
    #    (b) compute the total purchase price inclusively.
    # ------------------------------------------------------------------
    components = list_monetary_components(target)

    # (a) Locate contingent consideration amount.
    # We do a case-insensitive search because the DB may store variations such
    # as "Contingent Consideration" or "contingent consideration".
    contingent_label = None
    for comp in components:
        if comp.lower() == "contingent consideration":
            contingent_label = comp
            break
    if contingent_label is None:
        raise RuntimeError("Contingent consideration component not found for target: " + target)

    contingent_amt = get_component_amount(target, contingent_label)

    # (b) Compute aggregate purchase price via helper (sums only relevant comps)
    total_price = compute_total_purchase_price(target)

    # ------------------------------------------------------------------
    # 3. Calculate the ratio and format it as a percentage with one decimal
    # ------------------------------------------------------------------
    proportion_pct = (contingent_amt / total_price) * 100.0
    answer = f"{proportion_pct:.1f}%"

    # ------------------------------------------------------------------
    # 4. Persist
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
