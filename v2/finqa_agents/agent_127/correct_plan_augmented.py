import argparse

from tools_augmented import (
    list_metrics_containing,
    get_metric_id,
    get_metric_value,
    percentage_change,
)

"""correct_plan_augmented.py
This script follows a *multi-hop* chain that mirrors how we expect an LLM
agent to reason with the augmented tool set.
Steps
-----
1. Discover the internal metric name for the allowance figure we need by
   searching for keywords.
2. Convert that metric name into its numeric `metric_id`.
3. Retrieve the values for 2008 and 2009 via the id.
4. Compute the percentage change.
The resulting answer is written to the file passed via `--output`.
"""


TARGET_KEYWORDS = "allowance for loan losses"  # broad enough, will match begin & end


def locate_relevant_metric_name() -> str:
    """Return the *unique* metric name that contains our keywords **and** the
    word 'beginning' (to avoid the similarly named 'end of year' metric).
    """
    candidate_names = list_metrics_containing(TARGET_KEYWORDS)
    # filter for the specific one that mentions "beginning"
    filtered = [n for n in candidate_names if "beginning" in n.lower()]
    if not filtered:
        raise RuntimeError("Failed to locate metric for 'allowance … beginning of year'.")
    # There should be exactly one such metric in the synthetic DB; pick first
    return filtered[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the correct metric name & id
    # ------------------------------------------------------------------
    metric_name = locate_relevant_metric_name()
    metric_id = get_metric_id(metric_name)

    # ------------------------------------------------------------------
    # 2. Pull numeric values for the two comparison years
    # ------------------------------------------------------------------
    value_2008 = get_metric_value(2008, metric_id)
    value_2009 = get_metric_value(2009, metric_id)

    # ------------------------------------------------------------------
    # 3. Compute percentage change 2008 → 2009
    # ------------------------------------------------------------------
    answer = percentage_change(value_2008, value_2009)  # returns e.g. "84%"

    # ------------------------------------------------------------------
    # 4. Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
