import argparse
from tools_augmented import (
    get_acquisition_info,
    get_total_assets_mil,
    get_assets_total_by_classification,
)


def compute_hard_asset_pct(company_name: str) -> str:
    """Compute percentage of hard (tangible) assets acquired.

    Hard assets correspond to the classification label
    "tangible_non_current" in the augmented database.
    """
    # ------------------------------------------------------------------
    # 1) Locate acquisition and grab its internal id
    # ------------------------------------------------------------------
    info = get_acquisition_info(company_name)
    if info is None:
        raise ValueError(f"Company '{company_name}' not found in DB.")

    acq_id = info["id"]

    # ------------------------------------------------------------------
    # 2) Pull dollar values (in $ millions)
    # ------------------------------------------------------------------
    total_assets = get_total_assets_mil(acq_id)
    if total_assets == 0:
        raise ZeroDivisionError("Total assets are zero – cannot compute percentage.")

    hard_assets = get_assets_total_by_classification(acq_id, "tangible_non_current")

    # ------------------------------------------------------------------
    # 3) Calculate and format percentage
    # ------------------------------------------------------------------
    pct = hard_assets / total_assets * 100
    return f"{pct:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Calculate hard-asset percentage for the Softer acquisition.")
    parser.add_argument("--output", required=True, help="Path to the file where the result will be written.")
    args = parser.parse_args()

    answer = compute_hard_asset_pct("So.f.ter S.p.A.")

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
