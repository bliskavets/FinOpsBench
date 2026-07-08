import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as e:  # pragma: no cover – evaluation harness provides it
    raise ImportError(
        "The 'smolagents' package is required for agent execution. Install it with:\n  pip install smolagents"
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific primitives (our augmented toolset for *restricted shares*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_vesting_buckets,
    list_nonzero_buckets_for_plan,
    get_bucket_numeric_year,
    get_shares_for_plan_and_bucket,
    get_daily_close,  # → optional / decoy
)

###############################################################################
# 1️⃣  Wrap every low-level function in a `Tool` so the LLM can call it.
###############################################################################


@_make_tool
def list_all_vesting_buckets_tool() -> List[str]:
    """Return every vesting-bucket name that exists in the finance DB (sorted)."""

    return list_all_vesting_buckets()


@_make_tool
def list_nonzero_buckets_for_plan_tool(plan: str) -> List[str]:
    """Buckets that have **non-zero** shares for the given restricted-stock *plan*.

    Args:
        plan: Name of the restricted-stock plan, e.g. "PlanA".

    Returns:
        A list of bucket names that contain a non-zero share count for the
        specified plan.
    """

    return list_nonzero_buckets_for_plan(plan)


@_make_tool
def get_bucket_numeric_year_tool(bucket_name: str) -> int:
    """Map *bucket_name* → integer year (non-numeric buckets ⇒ 9999).

    Args:
        bucket_name: The vesting bucket identifier (e.g. "2020", "thereafter").

    Returns:
        An integer representing the chronological year for ordering purposes.
    """

    return get_bucket_numeric_year(bucket_name)


@_make_tool
def get_shares_for_plan_and_bucket_tool(plan: str, bucket_name: str) -> int:
    """Return number of shares scheduled to vest for *plan* in *bucket*.

    Args:
        plan: Name of the restricted-stock plan (e.g. "PlanA").
        bucket_name: Vesting bucket identifier (e.g. "2021", "thereafter").

    Returns:
        The count of restricted shares (integer) that are scheduled to vest for
        the specified plan and bucket.
    """

    return get_shares_for_plan_and_bucket(plan, bucket_name)


###############################################################################
# Optional / distraction tool – not needed for the optimal plan
###############################################################################


@_make_tool
def get_daily_close_tool(symbol: str, trade_date: str) -> float:
    """(Irrelevant) closing price for *symbol* on *trade_date*.

    Args:
        symbol: Stock ticker symbol (e.g. "KMI").
        trade_date: Date in ISO format (YYYY-MM-DD).

    Returns:
        The closing price as a float.
    """

    return get_daily_close(symbol, trade_date)


# The list of tools exposed to the agent ------------------------------------------------
TOOLS: List[Tool] = [
    list_all_vesting_buckets_tool,
    list_nonzero_buckets_for_plan_tool,
    get_bucket_numeric_year_tool,
    get_shares_for_plan_and_bucket_tool,
    get_daily_close_tool,  # decoy
]

###############################################################################
# 2️⃣  Deterministic helper – used only by the test harness (no LLM involved)
###############################################################################

def compute_answer_via_tools(plan: str = "PlanA") -> str:
    """Compute the desired percentage using only the wrapped tools."""

    buckets = list_nonzero_buckets_for_plan(plan)
    total_shares = 0
    shares_after_2021 = 0
    for bucket in buckets:
        shares = get_shares_for_plan_and_bucket(plan, bucket)
        total_shares += shares
        if get_bucket_numeric_year(bucket) > 2021:
            shares_after_2021 += shares
    pct = round(shares_after_2021 / total_shares * 100)
    return f"{pct}%"


###############################################################################
# 3️⃣  Factory for an LLM-driven ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent wired to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=8,
        verbosity_level=15,
        return_full_result=True,
    )


###############################################################################
# 4️⃣  Command-line entry-point executed by the evaluation harness
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the restricted-shares QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File in which the agent's final answer will be stored")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's tool-call trace / reasoning will be saved",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chat model")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "output": agent_result.output,
    }
    # Include additional attributes if they exist (for easier debugging)
    for attr in ("messages", "steps", "intermediate_steps", "tool_calls"):
        if hasattr(agent_result, attr):
            verbose_payload[attr] = getattr(agent_result, attr)

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
