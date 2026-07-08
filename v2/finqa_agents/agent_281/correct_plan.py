import argparse
from tools import (
    get_acquisition_id,
    get_total_hard_assets_usd,
    get_total_assets_usd,
)


def compute_hard_asset_percentage(company_name: str) -> str:
    """Return the percentage of hard assets acquired for *company_name*.

    Parameters
    ----------
    company_name : str
        The legal name of the company that was acquired.

    Returns
    -------
    str
        Percentage formatted with one decimal place and a trailing "%", e.g. "16.7%".
    """
    # 1) Look-up internal acquisition record
    acq_id = get_acquisition_id(company_name)
    if acq_id is None:
        raise ValueError(f"Acquisition for '{company_name}' not found in synthetic DB.")

    # 2) Fetch dollar amounts (in $ millions) for numerator & denominator
    hard_assets = get_total_hard_assets_usd(acq_id)  # tangible PP&E
    total_assets = get_total_assets_usd(acq_id)

    if total_assets == 0:
        raise ZeroDivisionError("Total assets evaluated to zero; cannot compute percentage.")

    pct = hard_assets / total_assets * 100
    return f"{pct:.1f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of hard assets in the Softer acquisition using provided tools."
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer = compute_hard_asset_percentage("So.f.ter S.p.A.")

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
