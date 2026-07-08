import argparse
import json
import inspect
from pathlib import Path
from typing import Callable, List, Optional

from smolagents.models import OpenAIModel  # type: ignore
from smolagents import ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific augmented tool layer (share-repurchase scenario)
# ---------------------------------------------------------------------------
import tools_augmented as t  # noqa: E402 – runtime import after deps

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite DB exists so that every tool call succeeds.
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance_augmented.db")

def _ensure_augmented_db() -> None:  # noqa: D401 – simple helper
    """Create the augmented database on-the-fly if it is missing."""
    if _DB_PATH.exists():
        return

    import synthetic_db_generator_augmented as _dbgen  # local import only if required

    conn = _dbgen.make_connection(_DB_PATH)
    try:
        _dbgen.create_schema(conn)
        _dbgen.insert_seed_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Helper – wrap public functions from tools_augmented with smolagents Tool
# objects that contain fully-fledged docstrings so JSON-schema generation
# succeeds.
# ---------------------------------------------------------------------------

def _generate_docstring(fn: Callable) -> str:  # noqa: D401 – utility
    """Return a deterministic docstring for *fn* compatible with smolagents."""
    sig = inspect.signature(fn)
    args_block = ""
    if sig.parameters:
        lines = ["Args:"]
        for name in sig.parameters:
            lines.append(f"    {name}: Auto-generated parameter description.")
        args_block = "\n".join(lines)
    return (
        f"Wrapped tool for `{fn.__name__}`.\n\n"
        f"{args_block}\n"
        "Returns:\n"
        "    Output of the underlying function without modification."
    )


def _make_tool(fn: Callable) -> Callable:
    """Decorate *fn* with smolagents.tools.tool and inject a docstring."""
    fn.__doc__ = _generate_docstring(fn)  # type: ignore[attr-defined]
    return _tool(fn)


def _build_tool_list() -> List[Callable]:  # noqa: D401 – create tool list
    """Return every function exported in tools_augmented.__all__ as Tool objects."""
    tool_objs: List[Callable] = []
    for fname in getattr(t, "__all__", []):
        tool_objs.append(_make_tool(getattr(t, fname)))
    return tool_objs


# ---------------------------------------------------------------------------
# Factory – assemble the ToolCallingAgent wired with the dynamic tool list.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ready-to-run ToolCallingAgent instance."""

    _ensure_augmented_db()

    agent = ToolCallingAgent(
        tools=_build_tool_list(),
        model=OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base),  # type: ignore[arg-type]
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple runner
    parser = argparse.ArgumentParser(description="Run the share-repurchase QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI chat completion")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if set in env vars)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (for Azure / self-hosted endpoints)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(str(result.output).strip())

    # 4️⃣  Persist verbose artefacts for inspection – be tolerant of attribute changes
    verbose_payload = {
        "answer": result.output,
        "messages": getattr(result, "messages", None),
        # Newer versions of smolagents expose `calls`; older ones expose nothing – handle gracefully
        "tool_calls": getattr(result, "tool_calls", getattr(result, "calls", None)),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str))


if __name__ == "__main__":
    main()
