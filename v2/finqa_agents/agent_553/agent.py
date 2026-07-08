import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External deps (‒ smolagents ‒ will be available in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_event_losses,
    sum_values,
    get_annual_pre_tax_loss,
    compute_ratio,
    list_event_names,
    get_financial_metric,
)

###############################################################################
# 1.  Wrap the domain functions with @tool so the agent can call them         #
###############################################################################


@_make_tool
def get_event_losses_tool(year: int) -> List[float]:
    """Return the list of per-event pre-tax catastrophe losses for *year*.

    Args:
        year (int): Calendar year of interest (e.g., ``2014``).

    Returns:
        List[float]: A list of pre-tax losses (USD millions) for every
            qualifying catastrophe event that occurred in *year*.
    """
    return get_event_losses(year)


@_make_tool
def sum_values_tool(values: List[float], precision: int = 2) -> float:
    """Return the arithmetic **sum** of *values* rounded to *precision* decimals.

    Args:
        values (List[float]): Numeric values to be added.
        precision (int, optional): Number of decimal places to round the sum
            to. Defaults to ``2``.

    Returns:
        float: The rounded sum of *values*.
    """
    return sum_values(values, precision)


@_make_tool
def get_annual_pre_tax_loss_tool(year: int) -> float:
    """Return the *aggregate* pre-tax catastrophe loss for *year*.

    Args:
        year (int): Calendar year of interest (e.g., ``2013``).

    Returns:
        float: Total pre-tax catastrophe loss for the specified year (USD
            millions).
    """
    return get_annual_pre_tax_loss(year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute *(numerator ÷ denominator)* rounded to *precision* decimals.

    Args:
        numerator (float): Numerator value.
        denominator (float): Denominator value.  Must be non-zero.
        precision (int, optional): Decimal places to round the result to.
            Defaults to ``2``.

    Returns:
        float: The rounded ratio.
    """
    return compute_ratio(numerator, denominator, precision)

# ---------------------------- Distractor tools ----------------------------- #


@_make_tool
def list_event_names_tool(year: int) -> List[str]:
    """Return the names of catastrophe events that occurred in *year*.

    Args:
        year (int): Calendar year (e.g., ``2012``).

    Returns:
        List[str]: Event names, ordered by internal event id.
    """
    return list_event_names(year)


@_make_tool
def get_financial_metric_tool(year: int, metric: str) -> float:
    """Fetch a miscellaneous financial *metric* for *year* (decoy helper).

    Args:
        year (int): Calendar year.
        metric (str): Metric name, e.g. ``"net_income"``.

    Returns:
        float: The metric’s value (USD millions).
    """
    return get_financial_metric(year, metric)

###############################################################################
# 2.  Agent factory – builds either a real LLM-backed agent or a local mock  #
###############################################################################

def _build_real_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to the six tools above."""

    tool_objs = [
        get_event_losses_tool,
        sum_values_tool,
        get_annual_pre_tax_loss_tool,
        compute_ratio_tool,
        # Distractors
        list_event_names_tool,
        get_financial_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


class _MockAgent:  # noqa: D101 – lightweight stand-in for offline testing
    """A minimal drop-in replacement that *locally* executes the optimal plan."""

    def __init__(self):
        self.messages: List[Dict[str, Any]] = []  # captured for parity

    def run(self, _system_prompt: str):  # noqa: D401 – mimic real agent API
        # Optimal chain (mirrors *correct_plan_augmented.py*) -----------------
        losses_2014 = get_event_losses(2014)
        losses_2013 = get_event_losses(2013)
        total_2014 = sum_values(losses_2014, precision=2)
        total_2013 = sum_values(losses_2013, precision=2)
        ratio = compute_ratio(total_2014, total_2013, precision=2)

        class _Result:  # simple namespace wrapper
            def __init__(self, output: str, messages: List[Dict[str, Any]]):
                self.output = output
                self.messages = messages

        return _Result(output=str(ratio), messages=self.messages)


def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None):
    """Public factory that returns either a real or a *mock* agent.

    – Pass ``model_name='mock'`` (or set env var ``MOCK_AGENT=1``) to use the
      local mock that avoids any external API calls.
    """
    if model_name == "mock" or os.getenv("MOCK_AGENT") == "1":
        return _MockAgent()  # type: ignore[return-value]

    return _build_real_agent(model_name, api_key, api_base)

###############################################################################
# 3.  CLI entry-point – orchestrates prompt ingestion, agent run & outputs   #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the catastrophe-loss QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the OpenAI backend or 'mock'")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent -------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": str(getattr(result, "messages", "[]")),
    }

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
