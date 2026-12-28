"""Emit IDE MCP client config blocks from a harness profile.

Offline generator for operators wiring multiple IDE clients from one harness
profile. Does not spawn MCP, call cloud APIs, or run remediation.

Run:

    python examples/agents/emit_mcp_client_configs.py
    python examples/agents/emit_mcp_client_configs.py --client cursor
    python examples/agents/emit_mcp_client_configs.py \\
      --profile examples/agents/harness_profiles/sdk-cspm-agent.json \\
      --output artifacts/mcp-client-configs.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Literal

from ide_mcp_bindings import (
    build_anthropic_mcp_config,
    build_claude_desktop_mcp_config,
    build_codex_mcp_toml,
    build_continue_mcp_config,
    build_cortex_mcp_config,
    build_cursor_mcp_config,
    build_langchain_mcp_servers,
    build_openai_agents_mcp_server,
    build_windsurf_mcp_config,
    build_zed_context_servers,
)
from sdk_agent_common import DEFAULT_PROFILE, load_sdk_profile

ClientName = Literal[
    "cursor",
    "cortex",
    "windsurf",
    "codex",
    "zed",
    "langchain",
    "anthropic",
    "openai",
    "claude-desktop",
    "continue",
    "all",
]
CLIENT_NAMES: tuple[ClientName, ...] = (
    "cursor",
    "cortex",
    "windsurf",
    "codex",
    "zed",
    "langchain",
    "anthropic",
    "openai",
    "claude-desktop",
    "continue",
    "all",
)


def _client_payload(client: str, profile: dict[str, Any]) -> dict[str, Any]:
    if client == "cursor":
        return {
            "integration": "cursor_mcp_json",
            "config_path": ".cursor/mcp.json",
            "docs": "docs/integrations/cursor.md",
            "mcp_config": build_cursor_mcp_config(profile),
        }
    if client == "cortex":
        return {
            "integration": "cortex_mcp_json",
            "config_path": ".cortex/mcp.json",
            "docs": "docs/integrations/cortex.md",
            "mcp_config": build_cortex_mcp_config(profile),
        }
    if client == "windsurf":
        return {
            "integration": "windsurf_mcp_config_json",
            "config_path": "~/.codeium/windsurf/mcp_config.json",
            "docs": "docs/integrations/windsurf.md",
            "mcp_config": build_windsurf_mcp_config(profile),
            "path_note": "Replace server args with an absolute clone path before paste",
        }
    if client == "codex":
        return {
            "integration": "codex_config_toml",
            "config_path": "~/.codex/config.toml",
            "docs": "docs/integrations/codex.md",
            "mcp_toml": build_codex_mcp_toml(profile),
            "path_note": "Replace server args with an absolute clone path before paste",
        }
    if client == "zed":
        return {
            "integration": "zed_context_servers_json",
            "config_path": "~/.config/zed/settings.json",
            "docs": "docs/integrations/zed.md",
            "context_servers": build_zed_context_servers(profile),
            "path_note": "Replace server args with an absolute clone path before paste",
        }
    if client == "langchain":
        return {
            "integration": "langchain_mcp_adapters_stdio",
            "config_path": "MultiServerMCPClient(mcp_servers=...)",
            "docs": "docs/HARNESS.md",
            "mcp_servers": build_langchain_mcp_servers(profile),
            "anti_pattern": "do_not_wrap_skill_clis_as_langchain_tools",
        }
    if client == "anthropic":
        return {
            "integration": "anthropic_mcp_json",
            "config_path": "project .mcp.json or claude_desktop_config.json",
            "docs": "docs/AGENT_QUICKSTART.md",
            "mcp_config": build_anthropic_mcp_config(profile),
            "anti_pattern": "do_not_wrap_skill_clis_as_anthropic_tools",
        }
    if client == "openai":
        return {
            "integration": "openai_agents_mcp_server",
            "config_path": "openai.agents.McpServer(...)",
            "docs": "docs/AGENT_QUICKSTART.md",
            "mcp_server": build_openai_agents_mcp_server(profile),
            "anti_pattern": "do_not_wrap_skill_clis_as_openai_tools",
        }
    if client == "claude-desktop":
        return {
            "integration": "claude_desktop_mcp_json",
            "config_path": "~/Library/Application Support/Claude/claude_desktop_config.json",
            "docs": "docs/integrations/claude-desktop.md",
            "mcp_config": build_claude_desktop_mcp_config(profile),
            "path_note": "Replace server args with an absolute clone path before paste",
            "anti_pattern": "do_not_wrap_skill_clis_as_claude_desktop_tools",
        }
    if client == "continue":
        return {
            "integration": "continue_config_yaml",
            "config_path": "~/.continue/config.yaml",
            "docs": "docs/integrations/ide-agents.md",
            "mcp_config": build_continue_mcp_config(profile),
            "path_note": "Replace server args with an absolute clone path before paste",
            "anti_pattern": "do_not_wrap_skill_clis_as_continue_tools",
        }
    raise ValueError(f"unsupported client: {client}")


def emit_client_configs(profile: dict[str, Any], *, client: ClientName = "all") -> dict[str, Any]:
    selected = CLIENT_NAMES[:-1] if client == "all" else (client,)
    return {name: _client_payload(name, profile) for name in selected}


def build_mcp_client_bundle(
    profile: dict[str, Any], *, client: ClientName = "all"
) -> dict[str, Any]:
    return {
        "schema_version": "mcp-client-config-bundle-v1",
        "profile_id": profile.get("profile_id"),
        "clients": emit_client_configs(profile, client=client),
    }


MAX_BUNDLE_BYTES = 1024 * 1024


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def _check_bundle(path: Path, expected: dict[str, Any]) -> int:
    """Compare JSON data without running client commands or displaying config values."""
    try:
        if not path.is_file():
            raise ValueError("expected a regular file")
        with path.open("rb") as stream:
            data = stream.read(MAX_BUNDLE_BYTES + 1)
        if len(data) > MAX_BUNDLE_BYTES:
            raise ValueError("oversized bundle")
        actual = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object)
        normalized = json.dumps(actual, sort_keys=True, allow_nan=False)
    except (OSError, ValueError, RecursionError):
        print(
            "Cannot read bundle. Use valid UTF-8 JSON up to 1 MiB with unique keys.",
            file=sys.stderr,
        )
        return 2
    if normalized != json.dumps(expected, sort_keys=True):
        print("Bundle differs from the selected profile or client.", file=sys.stderr)
        return 1
    print("Bundle matches the selected profile and client.")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--profile",
        type=Path,
        default=DEFAULT_PROFILE,
        help="Harness profile JSON (default: harness_profiles/sdk-cspm-agent.json)",
    )
    parser.add_argument(
        "--client",
        choices=CLIENT_NAMES,
        default="all",
        help="Emit one client block or all ten MCP clients",
    )
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--check",
        type=Path,
        help="Compare an existing JSON bundle to the selected profile and client without writing",
    )
    action.add_argument(
        "--output",
        type=Path,
        help="Optional path to write JSON (stdout when omitted)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    profile = load_sdk_profile(args.profile)
    payload = build_mcp_client_bundle(profile, client=args.client)
    if args.check:
        return _check_bundle(args.check, payload)
    rendered = json.dumps(payload, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
