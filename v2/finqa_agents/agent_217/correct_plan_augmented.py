import argparse

from tools_augmented import (
    list_dilutive_equivalent_sources,
    get_dilutive_equivalent_by_source,
    list_available_share_metrics,
    get_share_metric,
    ratio_to_percentage,
)


FY_TARGET = 2014  # the fiscal year the question cares about
SBP_CODE = "SBP"  # mnemonic for share-based-plan dilutive equivalents
AVG_DILUTED_CODE = "AVG_DILUTED"  # total average common & equiv shares, assuming dilution


def compute_answer() -> str:
    """Follow a multi-hop, tool-driven plan to arrive at the requested percentage."""

    # ------------------------------------------------------------------
    # 1️⃣  Discover which dilutive-equivalent sources exist for FY-2014
    # ------------------------------------------------------------------
    sources = list_dilutive_equivalent_sources(FY_TARGET)
    if SBP_CODE not in sources:
        raise RuntimeError("Required SBP source not found in the database for FY-2014")

    # ------------------------------------------------------------------
    # 2️⃣  Fetch the numerator: dilutive share equivalents arising from
    #     share-based plans (expressed in thousands of shares)
    # ------------------------------------------------------------------
    numerator = get_dilutive_equivalent_by_source(FY_TARGET, SBP_CODE)

    # ------------------------------------------------------------------
    # 3️⃣  Discover available share metrics to make sure AVG_DILUTED exists
    # ------------------------------------------------------------------
    metrics_available = list_available_share_metrics(FY_TARGET)
    if AVG_DILUTED_CODE not in metrics_available:
        raise RuntimeError("AVG_DILUTED metric missing for FY-2014 — cannot proceed")

    # ------------------------------------------------------------------
    # 4️⃣  Fetch the denominator: total average common & equivalent shares
    # ------------------------------------------------------------------
    denominator = get_share_metric(FY_TARGET, AVG_DILUTED_CODE)

    # Both numerator and denominator are stored in the *same units*
    # (thousands of shares) so they cancel out when forming a ratio.

    # ------------------------------------------------------------------
    # 5️⃣  Convert to percentage with 2-decimal precision, e.g. '2.23%'
    # ------------------------------------------------------------------
    answer = ratio_to_percentage(numerator, denominator, decimals=2)
    return answer


def main():
    parser = argparse.ArgumentParser(description="Compute dilution percentage for FY-2014 using augmented tool-set")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_answer()

    # Persist answer so the evaluator can compare results
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
