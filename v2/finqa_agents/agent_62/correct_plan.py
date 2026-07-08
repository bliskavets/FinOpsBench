import argparse
from tools import (
    list_acquisition_targets,
    get_total_purchase_price,
    get_contingent_consideration_amount,
)


def _select_target(name_hint: str = "Sentinelle Medical") -> str:
    """Return the exact target name present in the DB that matches *name_hint*.

    The helper is useful in case there are spelling/casing differences between
    the scenario description and the stored value.
    """
    candidates = list_acquisition_targets()
    for target in candidates:
        if target.lower() == name_hint.lower():
            return target
    raise ValueError(
        f"Could not find acquisition target matching '{name_hint}'. Available: {candidates}"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to file where the answer should be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the relevant acquisition target (Sentinelle Medical)
    # ------------------------------------------------------------------
    target = _select_target("Sentinelle Medical")

    # ------------------------------------------------------------------
    # 2. Retrieve the two numeric inputs required for the calculation
    # ------------------------------------------------------------------
    total_purchase_price = get_total_purchase_price(target)
    contingent_consideration = get_contingent_consideration_amount(target)

    # ------------------------------------------------------------------
    # 3. Compute the percentage share of contingent consideration
    # ------------------------------------------------------------------
    portion_pct = (contingent_consideration / total_purchase_price) * 100

    # Round to one decimal place to match the expected presentation (e.g., 25.8%)
    answer = f"{portion_pct:.1f}%"

    # ------------------------------------------------------------------
    # 4. Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()