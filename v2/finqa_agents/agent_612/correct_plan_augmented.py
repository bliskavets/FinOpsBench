import argparse
import tools_augmented as tools

"""
correct_plan_augmented.py
=========================
Computes the answer to the question:
    "what are the natural gas prices as a percentage of the wti oil prices in 2017?"
using ONLY the public interface exposed in tools_augmented.py.

The chosen path intentionally performs multiple hops so that it reflects a
realistic reasoning chain an agent would have to discover:
    1. Fetch full commodity metadata to learn the internal IDs.
    2. Discover what yearly metrics are available for the target year (2017).
    3. Retrieve the *average* yearly metric for both commodities via the more
       generic `get_yearly_metric_value` (instead of the convenience wrapper).
    4. Compute the percentage relationship with the utility helper.

Although a shorter route exists (direct call to `get_yearly_average_price`),
this multi-hop plan better mirrors the complexity of the augmented tool set.
"""

def _resolve_average_price(commodity_name: str, year: int) -> float:
    """Helper that resolves the 'average' yearly price for a commodity.
    It shows an explicit discovery step for the available metrics first, then
    fetches the desired one.
    """
    # Step A: Retrieve commodity metadata to get the internal ID (adds a hop)
    meta = tools.get_commodity_details(commodity_name)
    cid = meta["id"]

    # Step B: Inspect which metrics exist for sanity / discovery
    metrics = tools.list_metrics_for_commodity_year(cid, year)
    if "average" not in [m.lower() for m in metrics]:
        raise RuntimeError(f"'average' metric not found for {commodity_name} in {year}")

    # Step C: Fetch the numeric value using the generic metric accessor
    value = tools.get_yearly_metric_value(cid, year, "average")
    if value is None:
        raise RuntimeError(f"Missing average price for {commodity_name} in {year}")
    return value


def main() -> str:
    target_year = 2017

    # Resolve prices for each commodity via multi-hop helper
    wti_price = _resolve_average_price("WTI Oil", target_year)
    natgas_price = _resolve_average_price("Natural Gas", target_year)

    # Compute the percentage relationship (Natural Gas vs WTI Oil)
    answer = tools.calculate_percentage(natgas_price, wti_price, precision=2)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
