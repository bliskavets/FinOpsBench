import argparse
from tools_augmented import (
    list_segments,
    list_financial_metrics,
    get_segment_id,
    get_metric_id,
    get_segment_metric_value,
)


################################################################################
# correct_plan_augmented.py                                                    #
# --------------------------------------------------------------------------- #
# This script demonstrates a *reference* multi-hop solution that an agent      #
# could discover by making use of the high-level helper tools exposed in       #
# ``tools_augmented.py``.  It reconstructs the required reasoning steps to    #
# answer the question:                                                         #
#                                                                              #
#   "What was the increase in industrial packaging sales between 2007 and     #
#    2008?"                                                                    #
#                                                                              #
# The plan intentionally mirrors the type of chain-of-thought an LLM agent     #
# would need to follow:                                                        #
#   (1) Discover available segments & metrics                                  #
#   (2) Resolve surrogate-key IDs from the human-readable names                #
#   (3) Fetch the relevant (segment, metric, year) facts                       #
#   (4) Calculate the delta                                                    #
################################################################################


def compute_sales_increase(segment_name: str, metric_name: str, year_start: int, year_end: int) -> int:
    """Compute `metric_name` increase for `segment_name` from year_start → year_end."""

    # -------------------------------------------------------------------
    # 1. Sanity-check that the provided names exist in the DB            
    # -------------------------------------------------------------------
    available_segments = set(list_segments())
    available_metrics = set(list_financial_metrics())

    if segment_name not in available_segments:
        raise ValueError(f"Segment '{segment_name}' not found. Available: {sorted(available_segments)}")

    if metric_name not in available_metrics:
        raise ValueError(f"Metric '{metric_name}' not found. Available: {sorted(available_metrics)}")

    # -------------------------------------------------------------------
    # 2. Resolve IDs                                                     
    # -------------------------------------------------------------------
    seg_id = get_segment_id(segment_name)
    met_id = get_metric_id(metric_name)

    if seg_id is None or met_id is None:
        raise RuntimeError("Failed to resolve internal IDs – database may be corrupted.")

    # -------------------------------------------------------------------
    # 3. Retrieve values for both years                                  
    # -------------------------------------------------------------------
    value_start = get_segment_metric_value(seg_id, met_id, year_start)
    value_end = get_segment_metric_value(seg_id, met_id, year_end)

    if value_start is None or value_end is None:
        raise ValueError(
            f"Missing data: {segment_name} – {metric_name} for {year_start} or {year_end}"
        )

    # -------------------------------------------------------------------
    # 4. Compute and return the increase                                 
    # -------------------------------------------------------------------
    return value_end - value_start


def main():
    parser = argparse.ArgumentParser(description="Compute the increase in Industrial Packaging sales between 2007 and 2008 using the augmented toolset.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    increase = compute_sales_increase(
        segment_name="Industrial Packaging",
        metric_name="sales",
        year_start=2007,
        year_end=2008,
    )

    with open(args.output, "w") as fp:
        fp.write(str(increase))


if __name__ == "__main__":
    main()
