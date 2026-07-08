import argparse
from tools_augmented import (
    get_company_cumulative_return,
    get_peer_group_average_cumulative_return,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # Step-1: fetch CME Group cumulative return for year-end 2010
    cme_company_name = "cme group inc."
    target_year = 2010
    cme_return = get_company_cumulative_return(cme_company_name, target_year)
    if cme_return is None:
        raise ValueError(f"Missing cumulative return for {cme_company_name} in {target_year}.")

    # Step-2: compute the peer-group average cumulative return for the same year
    peer_group_name = "new peer group"
    peer_group_avg = get_peer_group_average_cumulative_return(peer_group_name, target_year)
    if peer_group_avg is None:
        raise ValueError(
            f"Unable to compute average cumulative return for peer group '{peer_group_name}' in {target_year}."
        )

    # Step-3: Compare the two values
    answer = "yes" if cme_return > peer_group_avg else "no"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()