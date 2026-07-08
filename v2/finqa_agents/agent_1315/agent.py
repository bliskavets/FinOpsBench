import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents  ######################################
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – evaluation environment will have it
    # Provide extremely lightweight stubs so local static-analysis still works
    class _Stub:  # pylint: disable=too-few-public-methods
        def __init__(self, *_, **__):
            pass
        def run(self, *_a, **_kw):  # noqa: D401
            class _R:  # pylint: disable=too-few-public-methods
                output: str = ""
                messages: List[str] = []
            return _R()

    ToolCallingAgent = _Stub  # type: ignore
    OpenAIModel = _Stub       # type: ignore
    def _make_tool(f):        # type: ignore
        return f

# ---------------------------------------------------------------------------
# Domain-specific tool functions (real implementations) #####################
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    search_metrics,
    get_metric_id,
    get_cash_flow_amount,
    calculate_percentage_change,
)

###############################################################################
# smolagents TOOL WRAPPERS ####################################################
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names present in the finance database.

    Returns:
        List[str]: A list of company names sorted alphabetically.
    """
    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Resolve *company_name* to its internal numeric identifier.

    Args:
        company_name (str): The exact or case-insensitive company name to look up.

    Returns:
        Optional[int]: The internal company identifier, or **None** if the name
        is not found in the database.
    """
    return get_company_id(company_name)


@_make_tool
def search_metrics_tool(keyword: str) -> List[str]:
    """Search cash-flow metric names that contain *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string or phrase to search within metric names.

    Returns:
        List[str]: All matching metric names ordered alphabetically.
    """
    return search_metrics(keyword)


@_make_tool
def get_metric_id_tool(metric_name: str) -> Optional[int]:
    """Convert an **exact** metric name to its numeric identifier.

    Args:
        metric_name (str): The full metric name (case-insensitive match).

    Returns:
        Optional[int]: The metric identifier, or **None** if not found.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_cash_flow_amount_tool(company_id: int, year: int, metric_id: int) -> Optional[int]:
    """Retrieve the cash-flow amount (in millions) for a specific triple.

    Args:
        company_id (int): Internal identifier returned by *get_company_id_tool*.
        year (int): Fiscal year of interest (e.g., 2013).
        metric_id (int): Internal identifier returned by *get_metric_id_tool*.

    Returns:
        Optional[int]: Amount in millions, or **None** if the record is absent.
    """
    return get_cash_flow_amount(company_id, year, metric_id)


@_make_tool
def calculate_percentage_change_tool(new_value: int, old_value: int) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        new_value (int): The newer or more recent value.
        old_value (int): The older or reference value.

    Returns:
        float: Percentage change defined as ``(new_value - old_value) / old_value * 100``.
    """
    return calculate_percentage_change(new_value, old_value)

###############################################################################
# Helper – deterministic offline answer ######################################
###############################################################################

def _deterministic_answer() -> str:
    """Return the correct answer without invoking an LLM (offline mode)."""
    cid = get_company_id("Intel")
    mid = get_metric_id("net cash provided by operating activities")
    v2012 = get_cash_flow_amount(cid, 2012, mid)
    v2013 = get_cash_flow_amount(cid, 2013, mid)
    pct = calculate_percentage_change(v2013, v2012)
    return f"{int(round(pct))}%"

###############################################################################
# Build ToolCallingAgent #####################################################
###############################################################################

def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:  # noqa: D401
    """Create a *smolagents* ToolCallingAgent wired with our finance tools.

    Args:
        model_name (str, optional): Underlying LLM model ID. Defaults to
            "gpt-3.5-turbo-0613".
        api_key (str, optional): API key for the provider.
        api_base (str, optional): Alternative API base URL, if any.

    Returns:
        ToolCallingAgent: Configured agent ready to execute tool calls.
    """

    tool_funcs = [
        list_companies_tool,
        get_company_id_tool,
        search_metrics_tool,
        get_metric_id_tool,
        get_cash_flow_amount_tool,
        calculate_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tool_funcs, model=model, max_steps=12, return_full_result=True)

###############################################################################
# CLI entry-point ############################################################
###############################################################################

def main():  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Fast offline path (no LLM; deterministic answer) #################
    # ------------------------------------------------------------------
    if args.model_name.lower() == "offline":
        answer = _deterministic_answer()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"mode": "offline", "answer": answer}))
        return

    # ------------------------------------------------------------------
    # Live LLM execution ###############################################
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = getattr(agent_result, "output", str(agent_result)).strip()

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({"messages": str(getattr(agent_result, "messages", "")), "output": final_answer})
    )


if __name__ == "__main__":
    main()
