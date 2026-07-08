import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# External dependency: smolagents – very small wrapper around function-calling
# LLMs.  It is expected to be available inside the evaluation environment.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level helper functions that actually interact with the SQLite DB.
# They are defined in tools_augmented.py; we merely expose thin wrappers that
# conform to smolagents' JSON-schema expectations.
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_rate_alias,
    get_economic_report,
    get_rate_ids_for_report,
    filter_rate_ids_by_type,
    get_rate_value,
    compute_difference,
    list_available_rate_types,
    get_random_economic_headline,
)

################################################################################
# Tool wrappers (each decorated with @tool).  IMPORTANT: smolagents inspects the
# docstring to build a JSON schema, therefore every argument **must** be
# documented under an "Args:" section.
################################################################################


@_tool
def resolve_rate_alias_tool(alias: str) -> str:
    """Return the canonical identifier for an interest-rate **alias**.

    Args:
        alias: Human-readable description of an interest-rate type (e.g.
            "risk-free interest rate").

    Returns:
        Canonical identifier used internally in the database (e.g. "risk_free").
    """
    return resolve_rate_alias(alias)


@_tool
def get_economic_report_tool(year: int) -> Dict[str, str]:
    """Fetch metadata of the economic report for a given **year**.

    Args:
        year: Calendar year of the report (e.g. 2016).

    Returns:
        A dictionary with keys ``report_id, title, released_on, year``.
    """
    return get_economic_report(year)


@_tool
def get_rate_ids_for_report_tool(report_id: int) -> List[int]:
    """List all interest-rate record IDs associated with an economic report.

    Args:
        report_id: Primary-key identifier of the economic report.

    Returns:
        A list of integer ``rate_id`` values.
    """
    return get_rate_ids_for_report(report_id)


@_tool
def filter_rate_ids_by_type_tool(rate_ids: List[int], canonical_type: str) -> List[int]:
    """Filter ``rate_ids`` by **rate type**.

    Args:
        rate_ids: List of interest-rate identifiers to be filtered.
        canonical_type: Canonical rate-type string to retain (e.g. "risk_free").

    Returns:
        Sub-list of ``rate_ids`` whose rate_type equals ``canonical_type``.
    """
    return filter_rate_ids_by_type(rate_ids, canonical_type)


@_tool
def get_rate_value_tool(rate_id: int) -> float:
    """Return the numeric **percentage value** for an interest-rate row.

    Args:
        rate_id: Primary-key identifier of the interest-rate row.

    Returns:
        The rate value as a float (e.g. 1.15 meaning 1.15%).
    """
    return get_rate_value(rate_id)


@_tool
def compute_difference_tool(value_a: float, value_b: float) -> float:
    """Compute the absolute difference ``|value_a − value_b|``.

    Args:
        value_a: First numeric value.
        value_b: Second numeric value.

    Returns:
        Absolute difference between the two numbers.
    """
    return compute_difference(value_a, value_b)


# ─────────────────────── Distractor helpers (visible but unneeded) ───────────────────────


@_tool
def list_available_rate_types_tool() -> List[str]:
    """Return all distinct rate types stored in the database.

    This tool is **not necessary** to solve the benchmark question; it is here
    merely to increase the search space.

    Returns:
        List of canonical rate-type strings.
    """
    return list_available_rate_types()


@_tool
def get_random_economic_headline_tool(year: int) -> str:
    """Return the headline of the economic report for *year* (decoy tool).

    Args:
        year: Calendar year.

    Returns:
        Headline string of the requested economic report.
    """
    return get_random_economic_headline(year)


# ---------------------------------------------------------------------------
# Agent constructor
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a smolagents *ToolCallingAgent* wired to our tools.

    Args:
        model_name: OpenAI chat-model name.
        api_key:    OpenAI API key.
        api_base:   Optional non-standard base URL for the API.

    Returns:
        An initialised ``ToolCallingAgent`` instance.
    """

    toolset = [
        resolve_rate_alias_tool,
        get_economic_report_tool,
        get_rate_ids_for_report_tool,
        filter_rate_ids_by_type_tool,
        get_rate_value_tool,
        compute_difference_tool,
        list_available_rate_types_tool,
        get_random_economic_headline_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=toolset,
        model=llm,
        max_steps=15,        # ample budget
        verbosity_level=20,  # keep reasoning trace for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – follows the specification in the instructions
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system-prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to dump the agent's reasoning and tool-call history",
    )

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Create agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)

    # 4️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
