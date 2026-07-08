import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the eval environment must supply smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (talk to the augmented SQLite DB via our wrappers)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_pool_names,
    find_pools_by_keyword,
    get_allowance_billion_for_pool,
    get_carrying_amount_billion_for_pool,
    get_misc_metric_for_pool,
    get_pools_in_category,
)

###############################################################################
# Wrap raw helper functions with smolagents-compatible Tool objects
###############################################################################

@make_tool
def list_all_pool_names_tool() -> List[str]:
    """Return every loan-pool name stored in the synthetic finance database.

    Returns:
        A list of pool names, each as a string.
    """
    return list_all_pool_names()


@make_tool
def find_pools_by_keyword_tool(keyword: str) -> List[str]:
    """Return pool names that contain the provided *keyword*.

    Args:
        keyword: Sub-string to search for (case-insensitive).

    Returns:
        List of pool names that contain ``keyword``.
    """
    return find_pools_by_keyword(keyword)


@make_tool
def get_allowance_billion_for_pool_tool(pool_name: str) -> float:
    """Fetch the allowance for loan losses (billions of USD) for *pool_name*.

    Args:
        pool_name: Exact name of the pool (as returned by other tools).

    Returns:
        Allowance for loan losses expressed in **billions** of USD.
    """
    return get_allowance_billion_for_pool(pool_name)


@make_tool
def get_carrying_amount_billion_for_pool_tool(pool_name: str) -> float:
    """Fetch the net aggregate carrying amount (billions of USD) for *pool_name*.

    Args:
        pool_name: Exact name of the pool (as returned by other tools).

    Returns:
        Net aggregate carrying amount expressed in **billions** of USD.
    """
    return get_carrying_amount_billion_for_pool(pool_name)


# Extra / decoy tools – available to the agent but not required for the answer
@make_tool
def get_misc_metric_for_pool_tool(pool_name: str, metric_name: str) -> Optional[float]:
    """Return an unrelated metric value for *pool_name*, if it exists.

    Args:
        pool_name: Pool whose miscellaneous metric is requested.
        metric_name: Name of the metric to retrieve (e.g., ``average_default_rate``).

    Returns:
        The metric value as a float, or ``None`` if the metric is absent.
    """
    return get_misc_metric_for_pool(pool_name, metric_name)


@make_tool
def get_pools_in_category_tool(category: str) -> List[str]:
    """List all pools that belong to a specified *category* (e.g., "mortgage").

    Args:
        category: Pool category to filter by (case-sensitive, matches DB entry).

    Returns:
        List of pool names in the given ``category``.
    """
    return get_pools_in_category(category)


# ---------------------------------------------------------------------------
# Agent factory – bundles the tools with an LLM model
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to our finance tools.

    Args:
        model_name: HuggingFace / OpenAI chat-model name (e.g., ``gpt-3.5-turbo-0613``).
        api_key:    API key for the chosen model provider.
        api_base:   Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance ready to run.
    """

    tool_objects = [
        list_all_pool_names_tool,
        find_pools_by_keyword_tool,
        get_allowance_billion_for_pool_tool,
        get_carrying_amount_billion_for_pool_tool,
        get_misc_metric_for_pool_tool,
        get_pools_in_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,   # capture intermediate reasoning in verbose output
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative script
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="Where to dump reasoning & tool-call history (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var OPENAI_API_KEY if omitted)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # smolagents returns a dataclass-like object with `.output` & `.messages`
    if isinstance(result, str):  # fallback if library returns only a plain str
        final_answer = result.strip()
        verbose_payload = {"output": final_answer, "messages": []}
    else:
        final_answer = str(result.output).strip()
        verbose_payload = {"output": final_answer, "messages": result.messages}

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()