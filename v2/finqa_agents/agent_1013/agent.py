import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – *smolagents* must be available in the runtime.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – clearer message for evaluators
    raise ImportError(
        "The 'smolagents' package is required to run this agent. Install it via\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic comes from *tools_augmented.py*.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_share_classes,
    list_quarter_descriptions,
    get_quarter_price_high,
    get_quarter_price_low,
    compute_percentage_change,
    # distraction / auxiliary
    get_yearly_peak_price,
    get_noise_metric,
)

###############################################################################
#                        Tool wrapper definitions                             #
###############################################################################
# NOTE:  smolagents automatically generates JSON schemas from function
# docstrings.  The parser expects **Args:** and **Returns:** blocks.  All
# wrappers therefore follow that convention so that the evaluation does not
# fail because of malformed docstrings.
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the alphabetically sorted list of company names.

    Returns:
        List[str]:
            Every company name stored in the synthetic finance database.
    """

    return list_companies()


@_make_tool
def list_share_classes_tool(company_name: str) -> List[str]:
    """List share-class symbols for a company.

    Args:
        company_name (str):
            The exact company name as returned by *list_companies_tool*.

    Returns:
        List[str]:
            Symbols of the share classes (e.g. ["A", "B", "C"]).
    """

    return list_share_classes(company_name)


@_make_tool
def list_quarter_descriptions_tool(company_name: str, year: int) -> List[str]:
    """Return textual descriptions of all quarters for a given year.

    Args:
        company_name (str):
            Name of the company.
        year (int):
            Fiscal year (e.g. 2004).

    Returns:
        List[str]:
            Descriptions such as "quarter ended June 30".
    """

    return list_quarter_descriptions(company_name, year)


@_make_tool
def get_quarter_price_high_tool(
    company_name: str,
    share_class_symbol: str,
    year: int,
    quarter_description: str,
) -> float:
    """Retrieve the *high* share price for a specific quarter.

    Args:
        company_name (str):
            Name of the company.
        share_class_symbol (str):
            Share-class symbol (e.g. "A").
        year (int):
            Fiscal year (e.g. 2004).
        quarter_description (str):
            Exact quarter description as returned by
            *list_quarter_descriptions_tool*.

    Returns:
        float: The recorded **high** price.
    """

    return get_quarter_price_high(company_name, share_class_symbol, year, quarter_description)


@_make_tool
def get_quarter_price_low_tool(
    company_name: str,
    share_class_symbol: str,
    year: int,
    quarter_description: str,
) -> float:
    """Retrieve the *low* share price for a specific quarter.

    Args:
        company_name (str):
            Name of the company.
        share_class_symbol (str):
            Share-class symbol.
        year (int):
            Fiscal year.
        quarter_description (str):
            Quarter description string.

    Returns:
        float: The recorded **low** price.
    """

    return get_quarter_price_low(company_name, share_class_symbol, year, quarter_description)


@_make_tool
def compute_percentage_change_tool(from_value: float, to_value: float, decimal_places: int = 1) -> float:
    """Compute percentage change between two numbers.

    Args:
        from_value (float):
            Starting (base) value.
        to_value (float):
            Ending value.
        decimal_places (int, optional):
            Decimal precision for rounding. Defaults to **1**.

    Returns:
        float: Percentage change rounded to *decimal_places*.
    """

    return compute_percentage_change(from_value, to_value, decimal_places)

###############################################################################
# Distraction / auxiliary tools – truthful but not required for the answer
###############################################################################


@_make_tool
def get_yearly_peak_price_tool(company_name: str, share_class_symbol: str, year: int) -> float:
    """Return the maximum quarterly *high* price in a year (decoy function).

    Args:
        company_name (str):
            Company of interest.
        share_class_symbol (str):
            Share-class symbol.
        year (int):
            Fiscal year.

    Returns:
        float: Highest *high* price observed.
    """

    return get_yearly_peak_price(company_name, share_class_symbol, year)


@_make_tool
def get_noise_metric_tool(company_name: str, metric_name: str) -> float:
    """Return a dummy, irrelevant metric (pure distraction).

    Args:
        company_name (str):
            Any valid company name.
        metric_name (str):
            Arbitrary label for the metric.

    Returns:
        float: A meaningless numeric value.
    """

    return get_noise_metric(company_name, metric_name)

###############################################################################
#                          Agent construction helper                          #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Wire up all tools and build a *ToolCallingAgent* instance.

    Args:
        model_name (str, optional):
            Chat-model identifier. Defaults to **gpt-3.5-turbo-0613**.
        api_key (str, optional):
            OpenAI API key (can be supplied via env var instead).
        api_base (str, optional):
            Alternative base URL for self-hosted / Azure endpoints.

    Returns:
        ToolCallingAgent: Ready-to-run agent.
    """

    toolset = [
        list_companies_tool,
        list_share_classes_tool,
        list_quarter_descriptions_tool,
        get_quarter_price_high_tool,
        get_quarter_price_low_tool,
        compute_percentage_change_tool,
        # optional / noisy tools
        get_yearly_peak_price_tool,
        get_noise_metric_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                               CLI wrapper                                   #
###############################################################################

def _make_messages_jsonable(messages):
    """Convert *messages* returned by smolagents into JSON-serialisable objs."""

    serialisable = []
    for m in messages:
        # ChatMessage in smolagents mimics OpenAI schema; keep only primitives.
        serialisable.append({
            "role": getattr(m, "role", None),
            "content": getattr(m, "content", None),
            "name": getattr(m, "name", None),
            "tool": getattr(m, "tool", None),
        })
    return serialisable


def main():  # noqa: D401
    """Entry-point: run agent & persist its answer + verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt.")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="Where to write detailed JSON trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID to use.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional).")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Load system prompt text
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": _make_messages_jsonable(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
