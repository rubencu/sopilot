#!/usr/bin/env python3
"""SOPilot: activate, wrap, and install workflow-oriented Agent Skills."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Protocol


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
CONTRACT_FILENAME = "workflow-skill-orchestration.md"


class Adapter(Protocol):
    name: str
    install_help: str | None

    def default_destination(self) -> Path | None:
        """Return the adapter's default install destination, if it has one."""

    def write_metadata(
        self,
        skill_dir: Path,
        skill_name: str,
        description: str,
        allow_implicit_invocation: bool,
    ) -> None:
        """Write adapter-specific metadata after a skill has been wrapped."""

    def verify_metadata(
        self,
        skill_dir: Path,
        allow_implicit_invocation: bool,
    ) -> None:
        """Verify adapter-specific metadata after installation."""


class CodexAdapter:
    name = "codex"
    install_help = "Start a new Codex thread or restart Codex to load updated skills."

    def default_destination(self) -> Path:
        return Path(os.environ.get("CODEX_HOME", "~/.codex")).expanduser() / "skills"

    def write_metadata(
        self,
        skill_dir: Path,
        skill_name: str,
        description: str,
        allow_implicit_invocation: bool,
    ) -> None:
        agents_dir = skill_dir / "agents"
        agents_dir.mkdir(parents=True, exist_ok=True)
        display_name = skill_name.replace("-", " ").title()
        default_prompt = f"Use ${skill_name} to run the {display_name} workflow."
        metadata = f"""interface:
  display_name: {_yaml_quote(display_name)}
  short_description: {_yaml_quote(_shorten(description))}
  default_prompt: {_yaml_quote(default_prompt)}

policy:
  allow_implicit_invocation: {str(allow_implicit_invocation).lower()}
"""
        (agents_dir / "openai.yaml").write_text(metadata)

    def verify_metadata(
        self,
        skill_dir: Path,
        allow_implicit_invocation: bool,
    ) -> None:
        expected_policy = (
            f"allow_implicit_invocation: {str(allow_implicit_invocation).lower()}"
        )
        installed_metadata = skill_dir / "agents" / "openai.yaml"
        if expected_policy not in installed_metadata.read_text():
            raise SystemExit(
                f"Installed skill missing Codex policy: {installed_metadata}"
            )


class NoAdapter:
    name = "none"
    install_help = None

    def default_destination(self) -> None:
        return None

    def write_metadata(
        self,
        skill_dir: Path,
        skill_name: str,
        description: str,
        allow_implicit_invocation: bool,
    ) -> None:
        return None

    def verify_metadata(
        self,
        skill_dir: Path,
        allow_implicit_invocation: bool,
    ) -> None:
        return None


ADAPTERS: dict[str, Adapter] = {
    "codex": CodexAdapter(),
    "none": NoAdapter(),
}


def default_contract_path() -> Path:
    return SKILL_DIR / "contracts" / CONTRACT_FILENAME


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="sopilot",
        description="Activate, wrap, and install workflow-oriented Agent Skills.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    activate_parser = subparsers.add_parser(
        "activate", help="Resolve a workflow skill for runtime SOPilot control"
    )
    activate_parser.add_argument(
        "target",
        help="Skill name, $skill mention, skill directory, or SKILL.md path",
    )
    activate_parser.add_argument(
        "--contract",
        default=str(default_contract_path()),
        help="Markdown contract to apply at runtime",
    )
    activate_parser.add_argument(
        "--adapter",
        choices=sorted(ADAPTERS),
        default="codex",
        help="Agent adapter used to choose default skill search paths",
    )
    activate_parser.add_argument(
        "--skills-dir",
        action="append",
        default=[],
        help="Additional directory containing skill folders; may be repeated",
    )
    activate_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a machine-readable JSON summary for agent clients",
    )

    wrap_parser = subparsers.add_parser(
        "wrap", help="Wrap an existing Agent Skills directory"
    )
    wrap_parser.add_argument("skills_dir", help="Directory containing skill folders")
    wrap_parser.add_argument(
        "--output-dir",
        required=True,
        help="Directory where wrapped skills will be written",
    )
    wrap_parser.add_argument(
        "--contract",
        default=str(default_contract_path()),
        help="Markdown contract to prepend to each SKILL.md",
    )
    wrap_parser.add_argument(
        "--adapter",
        choices=sorted(ADAPTERS),
        default="codex",
        help="Agent adapter metadata to add; use 'none' for contract-only output",
    )
    wrap_parser.add_argument(
        "--allow-implicit-invocation",
        action="store_true",
        help="Allow implicit invocation when the selected adapter supports it",
    )
    wrap_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a machine-readable JSON summary for agent clients",
    )

    install_parser = subparsers.add_parser(
        "install", help="Wrap and install an Agent Skills directory"
    )
    install_parser.add_argument("skills_dir", help="Directory containing skill folders")
    install_parser.add_argument(
        "--dest",
        help=(
            "Destination skills directory. Defaults to the selected adapter's "
            "install path."
        ),
    )
    install_parser.add_argument(
        "--contract",
        default=str(default_contract_path()),
        help="Markdown contract to prepend to each SKILL.md",
    )
    install_parser.add_argument(
        "--adapter",
        choices=sorted(ADAPTERS),
        default="codex",
        help="Agent adapter metadata to add; use 'none' for contract-only output",
    )
    install_parser.add_argument(
        "--allow-implicit-invocation",
        action="store_true",
        help="Allow implicit invocation when the selected adapter supports it",
    )
    install_parser.add_argument(
        "--keep-workdir",
        action="store_true",
        help="Keep the temporary generated/wrapped skill directories",
    )
    install_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a machine-readable JSON summary for agent clients",
    )

    args = parser.parse_args()

    if args.command == "activate":
        activation = activate_skill(
            target=args.target,
            contract_path=Path(args.contract),
            adapter=get_adapter(args.adapter),
            extra_skill_dirs=[Path(path) for path in args.skills_dir],
        )
        if args.json:
            emit_json(activation)
        else:
            print(f"Activate workflow skill: {activation['skill_name']}")
            print(f"Skill path: {activation['skill_path']}")
            print(f"Contract path: {activation['contract_path']}")
            print("Runtime only: do not modify the target skill.")
        return 0

    if args.command == "wrap":
        adapter = get_adapter(args.adapter)
        wrapped_skills = wrap_skills(
            skills_dir=Path(args.skills_dir),
            output_dir=Path(args.output_dir),
            contract_path=Path(args.contract),
            adapter=adapter,
            allow_implicit_invocation=args.allow_implicit_invocation,
            emit_progress=not args.json,
        )
        if args.json:
            emit_json(
                {
                    "command": "wrap",
                    "adapter": adapter.name,
                    "output_dir": str(Path(args.output_dir).expanduser()),
                    "wrapped_skills": [str(path) for path in wrapped_skills],
                }
            )
        return 0

    if args.command == "install":
        install_skills(args)
        return 0

    parser.error(f"Unsupported command: {args.command}")
    return 2


def activate_skill(
    target: str,
    contract_path: Path,
    adapter: Adapter,
    extra_skill_dirs: list[Path],
) -> dict[str, object]:
    contract_path = contract_path.expanduser()
    if not contract_path.exists():
        raise SystemExit(f"Contract file does not exist: {contract_path}")

    skill_path = resolve_skill_file(target, adapter, extra_skill_dirs)
    skill_content = skill_path.read_text()
    normalized_target = normalize_skill_target(target)

    return {
        "command": "activate",
        "runtime_only": True,
        "target": normalized_target,
        "skill_name": skill_path.parent.name,
        "skill_path": str(skill_path),
        "contract_path": str(contract_path),
        "already_contains_contract": has_orchestration_contract(skill_content),
        "instructions": [
            "Read contract_path completely.",
            "Read skill_path completely.",
            "Treat the target skill as the active workflow for this invocation only.",
            "Apply the contract to control step advancement, checkpoints, and delegation.",
            (
                "While the target workflow is stopped at a prompt or checkpoint, "
                "treat the next user message as target workflow input unless the "
                "user explicitly asks to pause, cancel, stop, or switch away."
            ),
            (
                "Do not infer a workflow switch from the content, domain, or "
                "apparent intent of a user response."
            ),
            (
                "Use other skills and tools only as delegated subroutines inside "
                "the current target workflow step."
            ),
            (
                "Do not modify, wrap, install, or replace the target skill unless "
                "the user explicitly asks."
            ),
        ],
    }


def install_skills(args: argparse.Namespace) -> None:
    adapter = get_adapter(args.adapter)
    dest = resolve_destination(adapter, args.dest)
    timestamp = dt.datetime.now(dt.UTC).strftime("%Y%m%d%H%M%S%f")
    temp_root = Path(tempfile.mkdtemp(prefix="sopilot-"))
    wrapped_dir = temp_root / "wrapped"

    try:
        wrapped_skills = wrap_skills(
            skills_dir=Path(args.skills_dir),
            output_dir=wrapped_dir,
            contract_path=Path(args.contract),
            adapter=adapter,
            allow_implicit_invocation=args.allow_implicit_invocation,
            emit_progress=not args.json,
        )
        backup_dir = backup_existing_skills(dest, wrapped_dir, timestamp)
        installed_skills = install_wrapped_skills(dest, wrapped_dir)
        verify_install(
            dest,
            wrapped_dir,
            adapter=adapter,
            allow_implicit_invocation=args.allow_implicit_invocation,
        )

        if args.json:
            emit_json(
                {
                    "command": "install",
                    "adapter": adapter.name,
                    "destination": str(dest),
                    "backup_dir": str(backup_dir),
                    "skill_names": [path.parent.name for path in wrapped_skills],
                    "installed_skills": [str(path) for path in installed_skills],
                    "reload_hint": adapter.install_help,
                    "kept_workdir": str(temp_root) if args.keep_workdir else None,
                }
            )
        else:
            print(f"Installed workflow skills into: {dest}")
            print(f"Backup directory: {backup_dir}")
            if adapter.install_help:
                print(adapter.install_help)
        if args.keep_workdir:
            if not args.json:
                print(f"Kept working directory: {temp_root}")
    finally:
        if not args.keep_workdir:
            shutil.rmtree(temp_root, ignore_errors=True)


def wrap_skills(
    skills_dir: Path,
    output_dir: Path,
    contract_path: Path,
    adapter: Adapter,
    allow_implicit_invocation: bool,
    emit_progress: bool = True,
) -> list[Path]:
    skills_dir = skills_dir.expanduser()
    output_dir = output_dir.expanduser()
    contract = load_contract(contract_path)

    if not skills_dir.exists():
        raise SystemExit(f"Skills directory does not exist: {skills_dir}")

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    skill_files = sorted(skills_dir.glob("*/SKILL.md"))
    if not skill_files:
        raise SystemExit(f"No skill directories with SKILL.md found in: {skills_dir}")

    wrapped_skills: list[Path] = []
    for skill_file in skill_files:
        skill_name = skill_file.parent.name
        target_dir = output_dir / skill_name
        shutil.copytree(skill_file.parent, target_dir)
        target_skill = target_dir / "SKILL.md"
        original = target_skill.read_text()
        target_skill.write_text(inject_contract(original, contract))
        adapter.write_metadata(
            target_dir,
            skill_name,
            description=extract_description(original),
            allow_implicit_invocation=allow_implicit_invocation,
        )
        wrapped_skills.append(target_skill)
        if emit_progress:
            print(f"Wrapped skill: {target_skill}")
    return wrapped_skills


def emit_json(payload: dict[str, object]) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def get_adapter(name: str) -> Adapter:
    try:
        return ADAPTERS[name]
    except KeyError as exc:
        raise SystemExit(f"Unsupported adapter: {name}") from exc


def resolve_destination(adapter: Adapter, dest: str | None) -> Path:
    if dest:
        return Path(dest).expanduser()

    default_dest = adapter.default_destination()
    if default_dest is None:
        raise SystemExit("--dest is required when --adapter none is used")
    return default_dest


def resolve_skill_file(
    target: str,
    adapter: Adapter,
    extra_skill_dirs: list[Path],
) -> Path:
    normalized = normalize_skill_target(target)
    explicit_path = explicit_skill_path(normalized)
    if explicit_path is not None:
        return explicit_path

    names = candidate_skill_names(normalized)
    matches: list[Path] = []
    for skills_dir in skill_search_dirs(adapter, extra_skill_dirs):
        for name in names:
            candidate = skills_dir / name / "SKILL.md"
            if candidate.exists():
                matches.append(candidate.resolve())

    unique_matches = dedupe_paths(matches)
    if unique_matches:
        return unique_matches[0]

    searched = "\n".join(
        f"- {path}" for path in skill_search_dirs(adapter, extra_skill_dirs)
    )
    raise SystemExit(
        f"Could not find skill '{normalized}'. Searched skill directories:\n{searched}"
    )


def normalize_skill_target(target: str) -> str:
    target = target.strip()
    while target.startswith("$"):
        target = target[1:]
    return target


def explicit_skill_path(target: str) -> Path | None:
    if not looks_like_path(target):
        return None

    path = Path(target).expanduser()
    if path.is_dir():
        path = path / "SKILL.md"
    if not path.exists():
        raise SystemExit(f"Skill path does not exist: {path}")
    if path.name != "SKILL.md":
        raise SystemExit(
            f"Skill path must be a SKILL.md file or skill directory: {path}"
        )
    return path.resolve()


def looks_like_path(value: str) -> bool:
    return (
        "/" in value
        or value.startswith(".")
        or value.startswith("~")
        or value.endswith(".md")
    )


def candidate_skill_names(target: str) -> list[str]:
    names = [target]
    if ":" in target:
        names.append(target.split(":", 1)[1])
    return list(dict.fromkeys(names))


def skill_search_dirs(adapter: Adapter, extra_skill_dirs: list[Path]) -> list[Path]:
    dirs: list[Path] = [path.expanduser() for path in extra_skill_dirs]

    dirs.extend(repo_skill_dirs(Path.cwd()))

    home = Path.home()
    default_dest = adapter.default_destination()
    if default_dest is not None:
        dirs.append(default_dest)
    dirs.extend(
        [
            home / ".codex" / "skills",
            home / ".agents" / "skills",
            Path("/etc/codex/skills"),
        ]
    )

    return [path for path in dedupe_paths(dirs) if path.exists()]


def repo_skill_dirs(cwd: Path) -> list[Path]:
    return [path / ".agents" / "skills" for path in [cwd, *cwd.parents]]


def dedupe_paths(paths: list[Path]) -> list[Path]:
    seen: set[Path] = set()
    unique: list[Path] = []
    for path in paths:
        resolved = path.expanduser().resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        unique.append(resolved)
    return unique


def load_contract(contract_path: Path) -> str:
    contract_path = contract_path.expanduser()
    if not contract_path.exists():
        raise SystemExit(f"Contract file does not exist: {contract_path}")
    contract = contract_path.read_text().strip()
    if "Workflow Skill Orchestration Contract" not in contract:
        raise SystemExit(f"Contract missing expected heading: {contract_path}")
    return contract + "\n\n"


def inject_contract(skill_content: str, contract: str) -> str:
    if has_orchestration_contract(skill_content):
        return skill_content
    if not skill_content.startswith("---"):
        return contract + skill_content

    closing = skill_content.find("\n---", 3)
    if closing == -1:
        return contract + skill_content

    frontmatter_end = skill_content.find("\n", closing + 4)
    if frontmatter_end == -1:
        return skill_content + "\n\n" + contract

    return (
        skill_content[: frontmatter_end + 1]
        + "\n"
        + contract
        + skill_content[frontmatter_end + 1 :].lstrip()
    )


def extract_description(skill_content: str) -> str:
    for line in skill_content.splitlines():
        if line.startswith("description:"):
            return line.split(":", 1)[1].strip().strip('"')
    return "Workflow skill wrapped by SOPilot."


def _shorten(value: str, limit: int = 160) -> str:
    compact = " ".join(value.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3].rstrip() + "..."


def _yaml_quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def backup_existing_skills(dest: Path, wrapped_dir: Path, timestamp: str) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    backup_dir = dest / f".backup-sopilot-{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)

    for skill_dir in sorted(wrapped_dir.iterdir()):
        if not skill_dir.is_dir():
            continue
        installed = dest / skill_dir.name
        if installed.exists():
            shutil.copytree(installed, backup_dir / skill_dir.name)

    return backup_dir


def install_wrapped_skills(dest: Path, wrapped_dir: Path) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    installed_skills: list[Path] = []
    for skill_dir in sorted(wrapped_dir.iterdir()):
        if not skill_dir.is_dir():
            continue
        target = dest / skill_dir.name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(skill_dir, target)
        installed_skills.append(target / "SKILL.md")
    return installed_skills


def verify_install(
    dest: Path, wrapped_dir: Path, adapter: Adapter, allow_implicit_invocation: bool
) -> None:
    for skill_dir in sorted(wrapped_dir.iterdir()):
        if not skill_dir.is_dir():
            continue
        installed_dir = dest / skill_dir.name
        installed_skill = installed_dir / "SKILL.md"
        if not has_orchestration_contract(installed_skill.read_text()):
            raise SystemExit(f"Installed skill missing contract: {installed_skill}")
        adapter.verify_metadata(installed_dir, allow_implicit_invocation)


def has_orchestration_contract(skill_content: str) -> bool:
    return "Skill Orchestration Contract" in skill_content


if __name__ == "__main__":
    raise SystemExit(main())
