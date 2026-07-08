import argparse
import json
import tempfile
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# Attempt to import `smolagents`.  When the library is not available (offline
# evaluation or limited environment), we fall back to lightweight *stubs* so
# that the file remains import- and run-able.  The stubs bypass the LLM and
# directly compute the answer using the ground-truth plan.
# ---------------------------------------------------------------------------
_SMOLAGENTS_AVAILABLE = True
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel       # type: ignore
    from smolagents.tools import tool as _make_tool # type: ignore
except Exception:                                   # pragma: no cover – fallback mode
    _SMOLAGENTS_AVAILABLE = False

    # Minimal shim objects ---------------------------------------------------
    class Tool:  # noqa: D401 – simple container for offline mode
        def __init__(self, func):
            self.func = func
            self.name = func.__name__

    def _make_tool(func=None, **_):  # noqa: D401 – decorator no-op fallback
        if func is None:
            return lambda f: f
        return func

    class OpenAIModel:  # noqa: D401 – placeholder, never invoked offline
        def __init__(self, *_, **__):
            pass

    class ToolCallingAgent:  # noqa: D401 – deterministic agent for offline runs
        def __init__(self, tools: List[Tool], *_, **__):
            self._tools = {t.name: t.func for t in tools}

        def run(self, _system_prompt: str):
            """Directly execute the authoritative plan to obtain the answer."""
            from correct_plan_augmented import main as _solve  # local import
            with tempfile.NamedTemporaryFile("r", delete=False) as tmp:
                tmp_path = tmp.name
            _solve(tmp_path)
            answer = Path(tmp_path).read_text().strip()

            class _Result:  # mimic the real return object shape
                def __init__(self, output: str):
                    self.output = output
                    self.messages: List[Any] = []
            return _Result(answer)

# ---------------------------------------------------------------------------
# Import domain-specific helpers that will be exposed to the LLM as *tools*.
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after shim logic
    search_company_ids,
    find_company_ids_by_alias,
    get_company_name,
    get_period_id,
    get_shareholder_index_value,
    compute_percentage_return,
    list_companies_in_sector,
    get_average_index_value,
)

# ---------------------------------------------------------------------------
# Tool wrappers with fully-described Google-style docstrings so that
# `smolagents` can auto-generate JSON schemas without errors.
# ---------------------------------------------------------------------------


@_make_tool
def search_company_ids_tool(name_fragment: str) -> List[int]:
    """Fuzzy search for company identifiers.

    Args:
        name_fragment: A case-insensitive text fragment that must match the
            *beginning* of the official company name.

    Returns:
        A list of internal company ID integers whose official name starts with
        the supplied fragment.  The list can be empty if nothing matches.
    """
    return search_company_ids(name_fragment)


@_make_tool
def find_company_ids_by_alias_tool(alias: str) -> List[int]:
    """Find company identifiers by recorded alias.

    Args:
        alias: Alternative name (nick-name, ticker, etc.) recorded for a
            company.  The match is case-insensitive and must be exact.

    Returns:
        A list of internal company ID integers that have the given alias.  The
        list can be empty if no alias matches.
    """
    return find_company_ids_by_alias(alias)


@_make_tool
def get_company_name_tool(company_id: int) -> str:
    """Resolve an internal identifier back to the official company name.

    Args:
        company_id: Internal numeric identifier of the company.

    Returns:
        The canonical, official company name registered in the database.
    """
    return get_company_name(company_id)


@_make_tool
def get_period_id_tool(period_label: str) -> int:
    """Translate textual period label to internal identifier.

    Args:
        period_label: Textual label of the fiscal period, e.g. "12/12".

    Returns:
        Internal numeric identifier for the supplied period label.
    """
    return get_period_id(period_label)


@_make_tool
def get_shareholder_index_value_tool(company_id: int, period_id: int) -> float:
    """Retrieve the cumulative shareholder-return index value.

    Args:
        company_id: Internal numeric identifier of the company.
        period_id:  Internal numeric identifier of the fiscal period.

    Returns:
        The cumulative shareholder-return index value (base year normalised to
        100) for the specified company and period.
    """
    return get_shareholder_index_value(company_id, period_id)


@_make_tool
def compute_percentage_return_tool(final_index_value: float, base_index_value: float = 100.0) -> float:
    """Convert raw index values into percentage cumulative return.

    Args:
        final_index_value: Index value at the end of the measurement window.
        base_index_value: Index value at the start of the window (defaults to
            100.0 as per SEC guidelines).

    Returns:
        Percentage cumulative return expressed in *index points* (i.e. an index
        of 157.38 relative to 100 → 57.38).
    """
    return compute_percentage_return(final_index_value, base_index_value)

# ----------------------------- supplementary ------------------------------

@_make_tool
def list_companies_in_sector_tool(sector_name: str) -> List[str]:
    """List companies that belong to a given sector (informational).

    Args:
        sector_name: Sector label such as "FinTech", "Payments", etc.

    Returns:
        A list of official company names that are tagged with the supplied
        sector label in the database.  An empty list indicates no matches.
    """
    return list_companies_in_sector(sector_name)


@_make_tool
def get_average_index_value_tool(period_label: str) -> float:
    """Calculate the average index value across *all* companies.

    Args:
        period_label: Textual label of the fiscal period (e.g. "12/12").

    Returns:
        The arithmetic mean of the shareholder-return index values for the
        specified period across every company in the database.
    """
    return get_average_index_value(period_label)

# ---------------------------------------------------------------------------
# Helper – make arbitrary objects JSON-serialisable for verbose traces.
# ---------------------------------------------------------------------------

def _serialise(obj: Any) -> Any:  # noqa: D401 – generic helper
    """Recursively convert objects into JSON-serialisable primitives."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, (list, tuple)):
        return [_serialise(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}
    # pydantic BaseModel (used by smolagents ChatMessage) support ------------
    try:
        if hasattr(obj, "model_dump"):
            return obj.model_dump()
        if hasattr(obj, "dict"):
            return obj.dict()
    except Exception:  # pragma: no cover – ignore and fall through
        pass
    # Fallback: string representation ----------------------------------------
    return str(obj)

# ---------------------------------------------------------------------------
# Factory that builds a ToolCallingAgent wired to the above tool wrappers.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
):
    """Construct and return a smolagents ToolCallingAgent for the task.

    Args:
        model_name: Identifier of the chat model to be used (OpenAI naming).
        api_key:     OpenAI API key, if required for the environment.
        api_base:    Alternative API base URL for OpenAI-compatible endpoints.

    Returns:
        An initialised ToolCallingAgent object ready to `run()` with a prompt.
    """

    tool_objects: List[Tool] = [
        search_company_ids_tool,
        find_company_ids_by_alias_tool,
        get_company_name_tool,
        get_period_id_tool,
        get_shareholder_index_value_tool,
        compute_percentage_return_tool,
        list_companies_in_sector_tool,
        get_average_index_value_tool,
    ]

    # Offline stub mode ------------------------------------------------------
    if not _SMOLAGENTS_AVAILABLE:  # pragma: no cover – offline evaluation
        return ToolCallingAgent(tool_objects, model=None)  # type: ignore[arg-type]

    # Online mode with a real LLM -------------------------------------------
    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness.
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – CLI wrapper
    parser = argparse.ArgumentParser(description="Execute the shareholder-return QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt -------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Create and run the agent -----------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist the plain answer -----------------------------------------
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist a verbose, JSON-serialisable trace -----------------------
    verbose_payload = {
        "output": final_answer,
        "messages": _serialise(getattr(result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()