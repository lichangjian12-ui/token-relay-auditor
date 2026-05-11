#!/usr/bin/env python3
"""Find the current Agent's model API config and optionally probe it.

The script is intentionally conservative:
- It redacts API keys in all output.
- By default it only discovers candidates.
- It only sends requests when --run-probe is passed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
PROBE_SCRIPT = SCRIPT_DIR / "probe_openai_compatible.py"


@dataclass
class Candidate:
    source: str
    provider: str = "openai-compatible"
    base_url: str | None = None
    api_key: str | None = None
    api_key_label: str | None = None
    model: str | None = None
    claimed_model: str | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return bool(self.base_url and self.api_key and self.model)


ENV_GROUPS = [
    {
        "name": "relay",
        "base": ["RELAY_BASE_URL"],
        "key": ["RELAY_API_KEY"],
        "model": ["RELAY_MODEL"],
        "claimed": ["CLAIMED_MODEL"],
    },
    {
        "name": "openai",
        "base": ["OPENAI_BASE_URL", "OPENAI_API_BASE", "OPENAI_API_BASE_URL"],
        "key": ["OPENAI_API_KEY"],
        "model": ["OPENAI_MODEL", "MODEL", "LLM_MODEL"],
        "claimed": ["CLAIMED_MODEL", "OPENAI_CLAIMED_MODEL"],
        "default_base": "https://api.openai.com/v1",
    },
    {
        "name": "litellm",
        "base": ["LITELLM_BASE_URL", "LITELLM_API_BASE", "LITELLM_PROXY_URL"],
        "key": ["LITELLM_API_KEY", "OPENAI_API_KEY"],
        "model": ["LITELLM_MODEL", "MODEL", "LLM_MODEL"],
        "claimed": ["CLAIMED_MODEL"],
    },
    {
        "name": "deepseek",
        "base": ["DEEPSEEK_BASE_URL", "DEEPSEEK_API_BASE"],
        "key": ["DEEPSEEK_API_KEY"],
        "model": ["DEEPSEEK_MODEL", "MODEL"],
        "claimed": ["CLAIMED_MODEL"],
        "default_base": "https://api.deepseek.com/v1",
    },
    {
        "name": "qwen",
        "base": ["QWEN_BASE_URL", "DASHSCOPE_BASE_URL"],
        "key": ["QWEN_API_KEY", "DASHSCOPE_API_KEY"],
        "model": ["QWEN_MODEL", "DASHSCOPE_MODEL", "MODEL"],
        "claimed": ["CLAIMED_MODEL"],
    },
]


CONFIG_FILENAMES = [
    ".env",
    ".env.local",
    ".env.development",
    ".env.production",
    ".aider.conf.yml",
    ".aider.conf.yaml",
    "aider.conf.yml",
    "litellm_config.yaml",
    "litellm.yaml",
    "opencode.json",
    "config.json",
]


HOME_CONFIGS = [
    "~/.continue/config.json",
    "~/.config/continue/config.json",
    "~/.config/opencode/config.json",
    "~/.config/opencode/opencode.json",
    "~/.opencode/config.json",
    "~/.aider.conf.yml",
    "~/.codex/config.toml",
]


def first_env(names: list[str]) -> tuple[str | None, str | None]:
    for name in names:
        value = os.getenv(name)
        if value:
            return name, value
    return None, None


def from_environment() -> list[Candidate]:
    candidates: list[Candidate] = []
    for group in ENV_GROUPS:
        base_label, base = first_env(group["base"])
        key_label, key = first_env(group["key"])
        model_label, model = first_env(group["model"])
        claimed_label, claimed = first_env(group["claimed"])
        if not base and key and group.get("default_base"):
            base = str(group["default_base"])
            base_label = "default"
        if any([base, key, model]):
            notes = []
            if base_label == "default":
                notes.append("base_url defaulted for provider")
            if model_label and model_label == "MODEL":
                notes.append("generic MODEL env var used")
            candidates.append(
                Candidate(
                    source=f"environment:{group['name']}",
                    base_url=base,
                    api_key=key,
                    api_key_label=key_label,
                    model=model,
                    claimed_model=claimed or model,
                    notes=notes,
                )
            )
    return candidates


def parse_env_like(text: str, source: str) -> list[Candidate]:
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*[:=]\s*(.+?)\s*$", line)
        if not match:
            continue
        key, value = match.groups()
        value = value.split(" #", 1)[0].strip().strip("'\"")
        values[key] = resolve_env_reference(value)
    return candidates_from_mapping(values, source)


def resolve_env_reference(value: str) -> str:
    match = re.fullmatch(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?", value)
    if match:
        return os.getenv(match.group(1), value)
    return value


def candidates_from_mapping(values: dict[str, Any], source: str) -> list[Candidate]:
    upper = {str(key).upper(): str(value) for key, value in values.items() if value is not None}
    old_env = os.environ.copy()
    try:
        os.environ.update(upper)
        candidates = from_environment()
    finally:
        os.environ.clear()
        os.environ.update(old_env)
    for candidate in candidates:
        candidate.source = source + ":" + candidate.source.split(":", 1)[1]
    return candidates


def flatten_json(value: Any, prefix: str = "") -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(value, dict):
        found.append(value)
        for item in value.values():
            found.extend(flatten_json(item, prefix))
    elif isinstance(value, list):
        for item in value:
            found.extend(flatten_json(item, prefix))
    return found


def lookup_any(mapping: dict[str, Any], names: list[str]) -> Any:
    lowered = {str(key).lower(): value for key, value in mapping.items()}
    for name in names:
        if name.lower() in lowered:
            return lowered[name.lower()]
    return None


def parse_json_config(text: str, source: str) -> list[Candidate]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []
    candidates: list[Candidate] = []
    for obj in flatten_json(data):
        base = lookup_any(obj, ["base_url", "baseUrl", "api_base", "apiBase", "apiBaseUrl", "openaiApiBase"])
        key = lookup_any(obj, ["api_key", "apiKey", "openaiApiKey"])
        model = lookup_any(obj, ["model", "modelName", "defaultModel"])
        claimed = lookup_any(obj, ["claimed_model", "claimedModel"])
        if any([base, key, model, claimed]):
            candidates.append(
                Candidate(
                    source=source,
                    base_url=str(base) if base else None,
                    api_key=resolve_env_reference(str(key)) if key else None,
                    api_key_label="json field" if key else None,
                    model=str(model) if model else None,
                    claimed_model=str(claimed or model) if (claimed or model) else None,
                )
            )
    return candidates


def candidate_files(root: Path, include_home: bool) -> list[Path]:
    files: list[Path] = []
    current = root.resolve()
    home = Path.home().resolve()
    for base in [current, *current.parents]:
        for name in CONFIG_FILENAMES:
            files.append(base / name)
        if base == home:
            break
    files.extend([current / ".continue" / "config.json", current / ".opencode" / "config.json"])
    if include_home:
        files.extend(Path(path).expanduser() for path in HOME_CONFIGS)
    unique: list[Path] = []
    seen: set[Path] = set()
    for path in files:
        if path not in seen:
            unique.append(path)
            seen.add(path)
    return unique


def from_files(root: Path, include_home: bool, max_bytes: int) -> list[Candidate]:
    candidates: list[Candidate] = []
    for path in candidate_files(root, include_home):
        try:
            if not path.is_file() or path.stat().st_size > max_bytes:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        source = f"file:{path}"
        if path.suffix.lower() == ".json":
            candidates.extend(parse_json_config(text, source))
        candidates.extend(parse_env_like(text, source))
    return candidates


def dedupe(candidates: list[Candidate]) -> list[Candidate]:
    unique: list[Candidate] = []
    seen: set[tuple[str | None, str | None, str | None, str | None]] = set()
    for candidate in candidates:
        key = (candidate.source, candidate.base_url, candidate.api_key_label or redact(candidate.api_key), candidate.model)
        if key in seen:
            continue
        unique.append(candidate)
        seen.add(key)
    return unique


def redact(value: str | None) -> str:
    if not value:
        return "(missing)"
    if len(value) <= 8:
        return "***"
    return f"{value[:4]}...{value[-4:]}"


def load_probe_module() -> Any:
    spec = importlib.util.spec_from_file_location("probe_openai_compatible", PROBE_SCRIPT)
    if not spec or not spec.loader:
        raise RuntimeError(f"Unable to load probe script: {PROBE_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def print_candidates(candidates: list[Candidate], root: Path, include_home: bool) -> None:
    print("# Agent API Self Check")
    print()
    print(f"- Root scanned: `{root}`")
    print(f"- Home configs scanned: {'yes' if include_home else 'no'}")
    print(f"- Candidates found: {len(candidates)}")
    print()
    if not candidates:
        print("No OpenAI-compatible API candidates were found.")
        print()
        print("Try setting RELAY_BASE_URL, RELAY_API_KEY, RELAY_MODEL, and CLAIMED_MODEL, or rerun with --include-home.")
        return
    print("| # | Complete | Source | Base URL | Model | Claimed | API key | Notes |")
    print("|---:|---:|---|---|---|---|---|---|")
    for idx, candidate in enumerate(candidates, start=1):
        print(
            "| {idx} | {complete} | `{source}` | `{base}` | `{model}` | `{claimed}` | `{key}` | {notes} |".format(
                idx=idx,
                complete="yes" if candidate.complete else "no",
                source=candidate.source,
                base=candidate.base_url or "(missing)",
                model=candidate.model or "(missing)",
                claimed=candidate.claimed_model or "(missing)",
                key=redact(candidate.api_key),
                notes=", ".join(candidate.notes) or "",
            )
        )
    print()
    print("To probe a complete candidate, rerun with:")
    print()
    print("```bash")
    print(f"python3 {Path(__file__).resolve()} --run-probe --candidate-index 1")
    print("```")


def candidate_to_json(candidate: Candidate) -> dict[str, Any]:
    return {
        "source": candidate.source,
        "provider": candidate.provider,
        "base_url": candidate.base_url,
        "api_key": redact(candidate.api_key),
        "api_key_label": candidate.api_key_label,
        "model": candidate.model,
        "claimed_model": candidate.claimed_model,
        "complete": candidate.complete,
        "notes": candidate.notes,
    }


def run_probe(candidate: Candidate, timeout: int, long_context: bool, output: str) -> None:
    if not candidate.complete:
        raise SystemExit("Selected candidate is incomplete. Need base_url, api_key, and model.")
    probe = load_probe_module()
    relay = probe.run_target(
        "agent-current",
        candidate.base_url,
        candidate.api_key,
        candidate.model,
        timeout,
        long_context,
    )
    report = {
        "tested_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "claimed_model": candidate.claimed_model or candidate.model,
        "target_path": "Current Agent API",
        "relay": relay,
        "baseline": None,
        "comparisons": [],
        "redacted_keys": {"relay": redact(candidate.api_key), "baseline": None},
        "agent_self_check": candidate_to_json(candidate),
    }
    if output == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("# Selected Agent API Candidate")
        print()
        print(f"- Source: `{candidate.source}`")
        print(f"- Base URL: `{candidate.base_url}`")
        print(f"- Model: `{candidate.model}`")
        print(f"- Claimed model: `{candidate.claimed_model or candidate.model}`")
        print(f"- API key: `{redact(candidate.api_key)}`")
        print()
        print(probe.markdown_report(report))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Discover and optionally probe the current Agent API config.")
    parser.add_argument("--agent", default="auto", help="Currently only 'auto' is supported.")
    parser.add_argument("--root", default=os.getcwd(), help="Project root to scan.")
    parser.add_argument("--include-home", action="store_true", help="Also scan common home Agent config paths.")
    parser.add_argument("--max-bytes", type=int, default=250_000, help="Skip config files larger than this.")
    parser.add_argument("--run-probe", action="store_true", help="Use the selected candidate to run API probes.")
    parser.add_argument("--candidate-index", type=int, default=1, help="1-based candidate index to probe.")
    parser.add_argument("--claimed-model", help="Override the claimed/human-facing model.")
    parser.add_argument("--model", help="Override the requested model.")
    parser.add_argument("--base-url", help="Override the detected base URL.")
    parser.add_argument("--api-key", help="Override the detected API key. Prefer env vars over CLI history.")
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--long-context", action="store_true")
    parser.add_argument("--output", choices=["markdown", "json"], default="markdown")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.agent != "auto":
        raise SystemExit("Only --agent auto is currently supported.")
    root = Path(args.root)
    candidates = dedupe(from_environment() + from_files(root, args.include_home, args.max_bytes))
    if args.output == "json" and not args.run_probe:
        print(
            json.dumps(
                {
                    "root": str(root),
                    "include_home": args.include_home,
                    "candidates": [candidate_to_json(candidate) for candidate in candidates],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    if not args.run_probe:
        print_candidates(candidates, root, args.include_home)
        return 0
    if not candidates:
        raise SystemExit("No candidates found. Set env vars or rerun with --include-home.")
    if args.candidate_index < 1 or args.candidate_index > len(candidates):
        raise SystemExit(f"--candidate-index must be between 1 and {len(candidates)}")
    candidate = candidates[args.candidate_index - 1]
    if args.base_url:
        candidate.base_url = args.base_url
    if args.api_key:
        candidate.api_key = args.api_key
        candidate.api_key_label = "cli override"
    if args.model:
        candidate.model = args.model
    if args.claimed_model:
        candidate.claimed_model = args.claimed_model
    run_probe(candidate, args.timeout, args.long_context, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
