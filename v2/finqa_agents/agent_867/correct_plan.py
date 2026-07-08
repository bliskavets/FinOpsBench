import argparse
from tools import get_cumulative_return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Entities exactly as they appear in the scenario description / database
    cme_entity = "cme group inc."
    peer_entity = "new peer group"
    target_year = 2010

    # Use the exposed tools to fetch the cumulative return figures
    cme_return = get_cumulative_return(cme_entity, target_year)
    peer_return = get_cumulative_return(peer_entity, target_year)

    if cme_return is None:
        raise ValueError(f"No cumulative return found for '{cme_entity}' in {target_year}.")
    if peer_return is None:
        raise ValueError(f"No cumulative return found for '{peer_entity}' in {target_year}.")

    # According to the definition, CME outperformed if its cumulative value is greater
    answer = "yes" if cme_return > peer_return else "no"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()