import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency (provided by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – offline environments
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    list_metric_names,
    find_metric_id,
    get_year_id,
    get_metric_value_by_ids,
    calculate_difference,
    average_metric,
    list_metrics_for_year,
)

###############################################################################
#                               TOOL WRAPPERS                                #
#   Each wrapper MUST have a fully-fledged Google-style docstring so that     #
#   *smolagents* can infer the JSON schema of its parameters and return type.#
###############################################################################

@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year recorded in the database.

    Returns:
        List[int]: A list of fiscal years (e.g., ``[2004, 2005, 2006]``) sorted
        in ascending order.
    """
    return list_fiscal_years()


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return **all** metric names known to the database.

    Returns:
        List[str]: Every metric name, including irrelevant decoys, sorted
        alphabetically.
    """
    return list_metric_names()


@_make_tool
def find_metric_id_tool(metric_name: str) -> int:
    """Resolve the *metric_id* for a given metric name.

    Args:
        metric_name (str): The **exact** name of the metric (case-sensitive),
            e.g., ``"Days Sales Outstanding"``.

    Returns:
        int: The internal numeric identifier that the database uses for the
        specified metric.
    """
    return find_metric_id(metric_name)


@_make_tool
def get_year_id_tool(fiscal_year: int) -> int:
    """Resolve the *year_id* for a given fiscal year.

    Args:
        fiscal_year (int): A fiscal year such as ``2006``.

    Returns:
        int: The internal numeric identifier corresponding to the supplied
        fiscal year.
    """
    return get_year_id(fiscal_year)


@_make_tool
def get_metric_value_by_ids_tool(year_id: int, metric_id: int) -> float:
    """Fetch the stored value for *(year_id, metric_id)*.

    Args:
        year_id (int): The internal identifier for the fiscal year (obtainable
            via :pyfunc:`get_year_id_tool`).
        metric_id (int): The internal identifier for the metric (obtainable via
            :pyfunc:`find_metric_id_tool`).

    Returns:
        float: The numeric value recorded in the database.
    """
    return get_metric_value_by_ids(year_id, metric_id)


@_make_tool
def calculate_difference_tool(newer_value: float, older_value: float) -> float:
    """Calculate ``newer_value − older_value``.

    Args:
        newer_value (float): The more recent figure (e.g., DSO for 2006).
        older_value (float): The older figure (e.g., DSO for 2005).

    Returns:
        float: The arithmetic difference.
    """
    return calculate_difference(newer_value, older_value)

# ---------------------------------------------------------------------------
# Optional / distracting helpers (not required for the optimal plan)
# ---------------------------------------------------------------------------

@_make_tool
def average_metric_tool(metric_name: str) -> float:
    """Return the average value of *metric_name* across all fiscal years.

    Args:
        metric_name (str): The metric whose average should be computed.

    Returns:
        float: The average value.
    """
    return average_metric(metric_name)


@_make_tool
def list_metrics_for_year_tool(fiscal_year: int) -> Dict[str, Any]:
    """Return a mapping of {metric_name: value} for one fiscal year.

    Args:
        fiscal_year (int): The fiscal year of interest.

    Returns:
        Dict[str, Any]: A dictionary whose keys are metric names and whose
        values are the associated figures for the specified year.
    """
    return list_metrics_for_year(fiscal_year)

###############################################################################
#                               AGENT BUILDER                                #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # type: ignore
    """Instantiate a **ToolCallingAgent** wired to every tool defined above.

    Args:
        model_name (str): The chat-model identifier (e.g., ``"gpt-3.5-turbo"``).
        api_key (Optional[str]): OpenAI API key.  If ``None``, network calls are
            disabled and the script falls back to an offline path.
        api_base (Optional[str]): Optional custom API base URL.

    Returns:
        ToolCallingAgent: The configured agent ready for inference.
    """

    all_tools = [
        list_fiscal_years_tool,
        list_metric_names_tool,
        find_metric_id_tool,
        get_year_id_tool,
        get_metric_value_by_ids_tool,
        calculate_difference_tool,
        average_metric_tool,
        list_metrics_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore

    return ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                        OFFLINE DETERMINISTIC FALLBACK                       #
###############################################################################

def _offline_answer() -> str:
    """Produce the correct answer without any LLM calls (fully deterministic)."""

    # 1. Ensure required fiscal years are present.
    if not {2005, 2006}.issubset(list_fiscal_years()):
        raise RuntimeError("Database does not contain fiscal years 2005 & 2006.")

    # 2. Resolve IDs.
    metric_id = find_metric_id("Days Sales Outstanding")
    yid_2005 = get_year_id(2005)
    yid_2006 = get_year_id(2006)

    # 3. Fetch raw metric values.
    dso_2005 = get_metric_value_by_ids(yid_2005, metric_id)
    dso_2006 = get_metric_value_by_ids(yid_2006, metric_id)

    # 4. Compute delta.
    delta = calculate_difference(dso_2006, dso_2005)

    # 5. Cast to int if whole number.
    return str(int(delta) if delta == int(delta) else delta)

###############################################################################
#                                     MAIN                                   #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent (DSO delta question).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key (if omitted, offline fallback is used)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL for the model")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing reasoning / tool calls",
    )
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Choose between LLM path and offline deterministic fallback.
    # ------------------------------------------------------------------
    if args.api_key is not None:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = result.output  # type: ignore
        verbose_blob: Dict[str, Any] = {
            "output": final_answer,
            "messages": str(result.messages),  # type: ignore
        }
    else:
        final_answer = _offline_answer()
        verbose_blob = {"output": final_answer, "messages": "offline-fallback"}

    # Persist results
    Path(args.output).write_text(final_answer.strip())
    Path(args.output_verbose).write_text(json.dumps(verbose_blob))


if __name__ == "__main__":
    main()