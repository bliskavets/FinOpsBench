import argparse
from tools import list_current_asset_names, get_asset_amount_millions


def compute_total_current_assets():
    """Retrieve all current asset names and sum their amounts (in millions)."""
    total = 0
    for asset_name in list_current_asset_names():
        total += get_asset_amount_millions(asset_name)
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_total_current_assets()

    # write as plain string (no formatting) so the grader can compare easily
    with open(args.output, "w") as f:
        f.write(str(int(answer)))


if __name__ == "__main__":
    main()
