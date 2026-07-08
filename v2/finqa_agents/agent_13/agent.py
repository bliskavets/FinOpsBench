import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: smolagents (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – required in eval image
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in *tools_augmented.py* (built in earlier steps)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 — imported after dependency guard
    list_available_companies,
    get_company_id,
    list_metric_codes,
    get_metric_id,
    list_years_with_data,
    get_financial_value,
    compute_absolute_percent_change,
    get_random_financial_quote,
)

################################################################################
#                               Tool wrappers                                   #
# Each public function below is decorated with `@tool` so that *smolagents*     #
# exposes it to the language model.  **smolagents requires** every parameter    #
# appearing in the signature **to be documented** in the docstring.  The thin   #
# wrappers simply forward to the underlying helper imported from                #
# *tools_augmented.py*.                                                         #
################################################################################


@_tool
def list_available_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all companies stored in the database.

    Returns:
        List[str]: Company names sorted A→Z.
    """

    return list_available_companies()


@_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal identifier (`company_id`) for a given company.

    Args:
        company_name (str): Exact name of the company as it appears in the DB.

    Returns:
        int: Numeric identifier that uniquely represents the company.
    """

    return get_company_id(company_name)


@_tool
def list_metric_codes_tool() -> List[str]:
    """List all financial metric *codes* tracked in the database.

    Returns:
        List[str]: Metric codes such as ``"net_revenue"`` or ``"operating_income"``.
    """

    return list_metric_codes()


@_tool
def get_metric_id_tool(metric_code: str) -> int:
    """Return the internal identifier (`metric_id`) for the specified metric code.

    Args:
        metric_code (str): Code of the metric, e.g., ``"net_revenue"``.

    Returns:
        int: Numeric identifier for the metric.
    """

    return get_metric_id(metric_code)


@_tool
def list_years_with_data_tool(company_id: int, metric_id: int) -> List[int]:
    """List fiscal years that have data for a (company, metric) pair.

    Args:
        company_id (int): Identifier of the company.
        metric_id  (int): Identifier of the metric.

    Returns:
        List[int]: Sorted list of years, e.g., ``[2006, 2007, 2008]``.
    """

    return list_years_with_data(company_id, metric_id)


@_tool
def get_financial_value_tool(company_id: int, metric_id: int, year: int) -> float:
    """Return the numeric value (USD *millions*) for (company, metric, year).

    Args:
        company_id (int): Identifier of the company.
        metric_id  (int): Identifier of the metric.
        year       (int): Fiscal year of interest.

    Returns:
        float: Financial value expressed in *millions* of USD.
    """

    return get_financial_value(company_id, metric_id, year)


@_tool
def compute_absolute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute the absolute percentage change between two numeric values.

    Args:
        old_value (float): Baseline value (denominator).
        new_value (float): Comparison value.

    Returns:
        float: ``|new − old| / old × 100`` rounded to one decimal place.
    """

    return compute_absolute_percent_change(old_value, new_value)


# A purely decorative / distractor tool – not necessary to answer the question
@_tool
def get_random_financial_quote_tool(company_name: str) -> str:
    """Return a random, tongue-in-cheek analyst quote about *company_name*.

    Args:
        company_name (str): Name of the company.

    Returns:
        str: Random quote. (This tool is **not** required for the task.)
    """

    return get_random_financial_quote(company_name)


# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent wired to the wrappers above
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name (str, optional): Chat-model identifier. Defaults to OpenAI's
            ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): API key for the LLM provider.
        api_base (str, optional): Custom base URL for on-prem / proxy endpoints.

    Returns:
        ToolCallingAgent: Configured agent ready to execute.
    """

    tool_objects = [
        list_available_companies_tool,
        get_company_id_tool,
        list_metric_codes_tool,
        get_metric_id_tool,
        list_years_with_data_tool,
        get_financial_value_tool,
        compute_absolute_percent_change_tool,
        get_random_financial_quote_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,         # plenty for a 2-hop task
        verbosity_level=1,    # keep stdout noise low (adjustable)
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – conforms to the spec in the environment description
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – CLI wrapper
    parser = argparse.ArgumentParser(description="Run the financial QA tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI (chat) model identifier.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed).")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional).")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call transcript will be stored.",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt ----------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate agent -----------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent -------------------------------------------------------------
    result = agent.run(system_prompt)
    # `result` is a smolagents.ChatResult object with `.output` and `.messages`

    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs -------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()