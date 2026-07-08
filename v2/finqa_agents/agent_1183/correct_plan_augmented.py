import argparse
from pathlib import Path

# Import the richer tool-set that sits on top of the augmented DB
from tools_augmented import (
    list_available_metrics,      # first we will enumerate what metrics exist
    fetch_metric_id,             # then obtain the internal id of the one we need
    fetch_metric_value,          # pull the numeric values for 2013 & 2014
    calculate_percent_change,    # small helper to compute the % change
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # -------------------------------------------------------------
    # 1. Discover the metric we are interested in                  
    # -------------------------------------------------------------
    # We *could* hard-code the metric name, but to make the chain   
    # longer we first list everything that exists and verify that  
    # "net revenue" is indeed present.
    # -------------------------------------------------------------
    available_metrics = list_available_metrics()
    if "net revenue" not in available_metrics:
        raise RuntimeError("The expected metric 'net revenue' was not found in the database.")

    # -------------------------------------------------------------
    # 2. Translate the human name -> internal metric_id            
    # -------------------------------------------------------------
    net_rev_metric_id = fetch_metric_id("net revenue")

    # -------------------------------------------------------------
    # 3. Pull the two yearly numbers we need                       
    # -------------------------------------------------------------
    revenue_2013 = fetch_metric_value(2013, net_rev_metric_id)
    revenue_2014 = fetch_metric_value(2014, net_rev_metric_id)

    # -------------------------------------------------------------
    # 4. Compute the percent change                                
    # -------------------------------------------------------------
    pct_change = calculate_percent_change(revenue_2013, revenue_2014)

    # -------------------------------------------------------------
    # 5. Produce the final answer string                           
    # -------------------------------------------------------------
    answer = f"{pct_change:.1f}%"  # example: "3.8%"

    # -------------------------------------------------------------
    # 6. Persist the answer to the requested output file           
    # -------------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
