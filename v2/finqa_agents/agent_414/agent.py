import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helpers (the ONLY way to reach the database)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_report_dates,
    get_disclosure_id,
    list_available_categories,
    get_category_id,
    get_official_total_net_notional,
    get_category_notional,
    compute_sum_of_all_category_notionals,
    get_energy_notional,
)

# ---------------------------------------------------------------------------
# smolagents tool-wrapper – keep import optional so static analysis still works
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _sa_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – allows importing w/o smolagents

    def _sa_tool(fn):  # noqa: D401 – minimal shim when smolagents absent
        return fn


###############################################################################
# 1️⃣  Wrap every helper in a smolagents-compatible Tool                     #
###############################################################################


@_sa_tool
def list_available_report_dates_tool() -> List[str]:
    """Return every disclosure date available in the database.

    Returns:
        A list of date strings in the format YYYY-MM-DD, ordered from most
        recent to oldest.
    """

    return list_available_report_dates()


@_sa_tool
def get_disclosure_id_tool(report_date: str) -> int:
    """Translate a disclosure *report date* into its internal identifier.

    Args:
        report_date: The disclosure date in the format ``YYYY-MM-DD``.

    Returns:
        The integer *disclosure_id* that uniquely identifies the filing in the
        database.
    """

    return get_disclosure_id(report_date)


@_sa_tool
def list_available_categories_tool() -> List[str]:
    """List every derivative *category* defined in the database.

    Returns:
        A list of category names sorted alphabetically (e.g., "Agriculture",
        "Energy").
    """

    return list_available_categories()


@_sa_tool
def get_category_id_tool(category_name: str) -> int:
    """Fetch the internal ID for a derivative *category*.

    Args:
        category_name: The exact category name as stored in the database
            (case-sensitive).

    Returns:
        Integer ID corresponding to the supplied ``category_name``.
    """

    return get_category_id(category_name)


@_sa_tool
def get_official_total_net_notional_tool(disclosure_id: int) -> float:
    """Return the *official* total net notional value for a disclosure.

    Args:
        disclosure_id: Internal identifier of the disclosure obtained via
            ``get_disclosure_id_tool``.

    Returns:
        The total net notional value in *millions* of USD.
    """

    return get_official_total_net_notional(disclosure_id)


@_sa_tool
def get_category_notional_tool(disclosure_id: int, category_id: int) -> float:
    """Return the notional amount for a specific (disclosure, category) pair.

    Args:
        disclosure_id: Internal disclosure identifier.
        category_id:   Internal category identifier.

    Returns:
        Notional amount in *millions* of USD for that (disclosure, category)
        pair.
    """

    return get_category_notional(disclosure_id, category_id)


# ---------------------------------------------------------------------------
# Extra – exposed on purpose to add possible confusion / longer reasoning path
# ---------------------------------------------------------------------------


@_sa_tool
def compute_sum_of_all_category_notionals_tool(disclosure_id: int) -> float:
    """Return the *sum* of notionals across **all** categories for a disclosure.

    Args:
        disclosure_id: Internal identifier of the disclosure.

    Returns:
        The arithmetic sum (in millions USD) of every category notional for the
        given disclosure.  May differ from the *official* total.
    """

    return compute_sum_of_all_category_notionals(disclosure_id)


@_sa_tool
def get_energy_notional_tool(report_date: str) -> float:
    """Convenience helper that returns the Energy-category notional.

    Args:
        report_date: Disclosure date in the format ``YYYY-MM-DD``.

    Returns:
        The Energy-related notional value (millions USD) for the provided date.
    """

    return get_energy_notional(report_date)


###############################################################################
# 2️⃣  Build the ToolCallingAgent                                           #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate a smolagents.ToolCallingAgent wired to every Tool above."""

    try:
        from smolagents import ToolCallingAgent  # type: ignore
        from smolagents.models import OpenAIModel  # type: ignore
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise ImportError(
            "The 'smolagents' package is required to run the agent. Install it via 'pip install smolagents'."
        ) from exc

    tools = [
        list_available_report_dates_tool,
        get_disclosure_id_tool,
        list_available_categories_tool,
        get_category_id_tool,
        get_official_total_net_notional_tool,
        get_category_notional_tool,
        compute_sum_of_all_category_notionals_tool,
        get_energy_notional_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean (full transcript saved separately)
        return_full_result=True,
    )


###############################################################################
# 3️⃣  CLI entry-point                                                      #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-agent on the provided prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the tool-enabled financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)

    args = parser.parse_args()

    # 1) Read the system prompt.
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2) Build and run the agent.
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3) Persist outputs.
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
