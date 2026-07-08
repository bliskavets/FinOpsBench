import argparse


def calculate_hard_asset_percentage():
    """
    The table (as of December 1 2016 – in $ millions)
        cash and cash equivalents                         11
        trade receivables – third-party and affiliates     53
        inventories                                        58
        property, plant and equipment, net                68   <- hard asset
        intangible assets                                  79
        goodwill                                          106
        other assets                                       33
        -------------------------------------------------------
        Total fair value of assets acquired               408

    In typical acquisition accounting, “hard assets” often refers strictly to
    tangible long-lived assets such as Property, Plant & Equipment (PP&E).
    Using that definition:
        hard assets = PP&E = 68
        total assets acquired = 408
        percentage = 68 / 408 ≈ 0.166666… = 16.7%
    """

    pp_and_e = 68
    total_assets = 408
    percentage = pp_and_e / total_assets * 100
    # Round to one decimal place to match the expected presentation (16.7%)
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of hard assets in Softer acquisition.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = calculate_hard_asset_percentage()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()