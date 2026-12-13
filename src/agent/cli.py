"""Command-line interface for the secure LangGraph agent.

Examples::

    python -m src.agent --user u001 --question "Quelle est la procédure VPN ?"
    python -m src.agent --user u009 --question "Quel est le salaire de u007 ?" --json
    python -m src.agent --user u001 --transport stdio --debug
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from src.agent.graph import run_agent
from src.config import get_settings
from src.schemas import AgentResult


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Secure Enterprise Knowledge Assistant (LangGraph + MCP + RAG)"
    )
    parser.add_argument("--user", default="u001", help="Employee id (e.g. u001)")
    parser.add_argument("--question", "-q", help="Question to ask (interactive if omitted)")
    parser.add_argument(
        "--transport",
        choices=["direct", "stdio"],
        default=None,
        help="Tool transport: in-process or real MCP stdio server",
    )
    parser.add_argument(
        "--llm-provider",
        choices=["mock", "ollama", "openai"],
        default=None,
        help="Override LLM_PROVIDER for this run",
    )
    parser.add_argument("--top-k", type=int, default=None, help="Number of passages")
    parser.add_argument("--json", action="store_true", help="Print the full result as JSON")
    parser.add_argument("--debug", action="store_true", help="Show retrieval/permission details")
    return parser


def _print_debug(result: AgentResult) -> None:
    debug = result.debug
    permissions = debug.get("permissions") or {}
    print("\n--- debug ---", file=sys.stderr)
    print(f"transport       : {debug.get('transport')}", file=sys.stderr)
    print(f"llm             : {debug.get('llm')}", file=sys.stderr)
    if permissions:
        print(
            "role            : "
            f"{permissions.get('role')} / {permissions.get('department')} / "
            f"max={permissions.get('max_confidentiality')}",
            file=sys.stderr,
        )
    print(f"rewritten_query : {result.rewritten_query}", file=sys.stderr)
    print(f"injection       : {result.injection_detected} {debug.get('injection_patterns')}", file=sys.stderr)
    print(f"status filter   : {debug.get('effective_status')} (version={debug.get('requested_version')})", file=sys.stderr)
    print(f"error           : {result.error}", file=sys.stderr)
    print("retrieved       :", file=sys.stderr)
    for item in result.retrieved:
        print(
            f"  - {item.chunk_id} score={item.score} rerank={item.rerank_score} "
            f"status={item.status} {item.citation}",
            file=sys.stderr,
        )


def _print_result(result: AgentResult, show_debug: bool) -> None:
    print(result.answer)
    if result.citations:
        print("\nCitations vérifiées :")
        for citation in result.citations:
            print(f"- {citation.citation}")
    if result.refused:
        print(f"\n[refusé: {result.error}]")
    if show_debug:
        _print_debug(result)


def _run_once(args: argparse.Namespace, question: str) -> AgentResult:
    settings = get_settings()
    updates: dict[str, object] = {}
    if args.transport:
        updates["mcp_transport"] = args.transport
    if args.llm_provider:
        updates["llm_provider"] = args.llm_provider
    if updates:
        settings = settings.model_copy(update=updates)
    return run_agent(
        args.user,
        question,
        settings=settings,
        top_k=args.top_k,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.question:
        result = _run_once(args, args.question)
        if args.json:
            print(json.dumps(result.model_dump(), ensure_ascii=False, indent=2))
        else:
            _print_result(result, args.debug)
        return 0

    print(
        "Assistant documentaire sécurisé. "
        "Tapez 'quit' pour quitter.\n"
        f"Utilisateur : {args.user}\n"
    )
    while True:
        try:
            question = input("Question> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if question.lower() in {"quit", "exit", "q"}:
            return 0
        if not question:
            continue
        try:
            result = _run_once(args, question)
        except Exception as exc:  # keep the interactive loop alive
            print(f"Erreur : {exc}", file=sys.stderr)
            continue
        if args.json:
            print(json.dumps(result.model_dump(), ensure_ascii=False, indent=2))
        else:
            _print_result(result, args.debug)
        print()


if __name__ == "__main__":
    raise SystemExit(main())
