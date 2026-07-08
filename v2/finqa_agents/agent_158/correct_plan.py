import argparse
from tools import get_assets, get_liabilities, compute_debt_to_asset_ratio

AS_OF_DATE = "2008-12-31"
ENTITIES = ["Juniperus", "JCHL"]

def main():
    parser = argparse.ArgumentParser(description="Derive combined debt-to-asset ratio for Juniperus and JCHL at 2008-12-31 using the provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file that will receive the final answer")
    args = parser.parse_args()

    # 1. Collect assets & liabilities for every entity separately (first hop)
    total_assets = 0.0
    total_liabilities = 0.0
    for ent in ENTITIES:
        assets = get_assets(ent, AS_OF_DATE)
        liabilities = get_liabilities(ent, AS_OF_DATE)
        total_assets += assets
        total_liabilities += liabilities

    # 2. Compute combined debt-to-asset ratio (second hop)
    ratio = compute_debt_to_asset_ratio(total_liabilities, total_assets, precision=2)

    # 3. Persist the answer
    with open(args.output, "w") as f:
        f.write(str(ratio))

if __name__ == "__main__":
    main()