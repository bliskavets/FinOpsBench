import argparse
from tools import (
    list_acquisitions,
    get_total_identifiable_net_assets,
    get_identified_intangible_assets,
    get_goodwill,
)


def compute_percentage(net_assets: float, intangible: float, goodwill: float) -> float:
    """Return percentage of net_assets over (net_assets + intangible + goodwill)."""
    denominator = net_assets + intangible + goodwill
    if denominator == 0:
        raise ValueError("Denominator is zero – cannot compute percentage.")
    return round((net_assets / denominator) * 100, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Decide which acquisition to analyse.
    # In the synthetic DB we currently have only one acquisition, but for
    # robustness we do this programmatically.
    # ------------------------------------------------------------------
    acquisitions = list_acquisitions()
    if not acquisitions:
        raise RuntimeError("No acquisitions found in the finance database.")

    # If several acquisitions exist, pick the one that contains the key data.
    # Here we fall back to the first in alphabetical order.
    acq_name = sorted(acquisitions)[0]

    # ------------------------------------------------------------------
    # 2. Gather the necessary figures via the tools.
    # ------------------------------------------------------------------
    net_assets = get_total_identifiable_net_assets(acq_name)
    intangible = get_identified_intangible_assets(acq_name)
    goodwill = get_goodwill(acq_name)

    # ------------------------------------------------------------------
    # 3. Compute the percentage and format the answer.
    # ------------------------------------------------------------------
    pct = compute_percentage(net_assets, intangible, goodwill)
    answer = f"{pct}%"

    # ------------------------------------------------------------------
    # 4. Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
