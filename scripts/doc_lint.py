#!/usr/bin/env python3
"""Lint help-me-learn documentation, links, enums, word budgets, and script alignment."""

from __future__ import annotations

import argparse
import ast
from collections import defaultdict
import json
from pathlib import Path
import re
import sys


EXPECTED_STATUSES = {
    "unassessed",
    "needs-practice",
    "demonstrated-with-help",
    "demonstrated-independently",
}

SKILL_MD_MAX_WORDS = 1200
REFERENCE_MD_MAX_WORDS = 1100

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
HTML_ATTR_RE = re.compile(r"""(?:href|src)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
HTML_ID_RE = re.compile(r"""<a\b[^>]*\b(?:id|name)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
URL_RE = re.compile(r"https?://[^\s)>\]\"']+")
STALE_PHASE_RE = re.compile(r"\bPhase\s+[1-4]\b|\bStill\s+planned\b", re.IGNORECASE)
STALE_SCHEMA_RE = re.compile(r"state-schema\.md")

FENCED_CODE_RE = re.compile(r"```.*?```|~~~.*?~~~", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")


class LintReport:
    def __init__(self) -> None:
        self.core_errors: list[str] = []
        self.sync_errors: list[str] = []
        self.warnings: list[str] = []
        self.word_counts: list[tuple[str, int, str]] = []

    def add_error(self, bucket: str, check: str, message: str) -> None:
        entry = f"[{check}] {message}"
        if bucket == "repo-sync":
            self.sync_errors.append(entry)
        else:
            self.core_errors.append(entry)

    def add_warning(self, check: str, message: str) -> None:
        self.warnings.append(f"[{check}] {message}")

    @property
    def ok(self) -> bool:
        return not self.core_errors and not self.sync_errors


def strip_frontmatter(text: str) -> str:
    if text.startswith("---\n") or text.startswith("---\r\n"):
        lines = text.splitlines(keepends=True)
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                return "".join(lines[idx + 1 :])
    return text


def strip_code_spans_and_fences(text: str) -> str:
    no_fences = FENCED_CODE_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    return INLINE_CODE_RE.sub("", no_fences)


def github_slug(heading_text: str) -> str:
    # Strip trailing ATX hashes if present.
    cleaned = re.sub(r"\s+#+\s*$", "", heading_text.strip())
    # Strip markdown links [label](url) -> label, inline formatting markers.
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    cleaned = cleaned.replace("`", "").replace("**", "").replace("__", "").replace("*", "")
    cleaned = cleaned.lower()
    out = []
    for ch in cleaned:
        if ch.isalnum() or ch in (" ", "-", "_"):
            out.append(ch)
    return "".join(out).strip().replace(" ", "-")


def extract_anchors(md_path: Path) -> set[str]:
    text = strip_frontmatter(md_path.read_text(encoding="utf-8"))
    anchors: set[str] = set()
    seen_counts: dict[str, int] = defaultdict(int)
    in_fence = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in HTML_ID_RE.finditer(line):
            anchors.add(match.group(1))
        heading = HEADING_RE.match(line)
        if heading:
            base = github_slug(heading.group(2))
            if not base:
                continue
            count = seen_counts[base]
            seen_counts[base] += 1
            slug = base if count == 0 else f"{base}-{count}"
            anchors.add(slug)
    return anchors


def extract_session_state_symbols(session_path: Path) -> dict[str, object]:
    source = session_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(session_path))
    statuses: set[str] | None = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "STATUSES":
                    statuses = set(ast.literal_eval(node.value))
    subcommands = set(
        re.findall(
            r'for command in \(([^)]+)\)',
            source,
        )
    )
    parsed_commands: set[str] = set()
    for tuple_body in subcommands:
        parsed_commands.update(re.findall(r'"([a-z0-9_-]+)"', tuple_body))
    cli_flags = set(re.findall(r'add_argument\(\s*"(--[a-z0-9-]+)"', source))
    return {
        "statuses": statuses,
        "subcommands": parsed_commands,
        "cli_flags": cli_flags,
        "source": source,
    }


def extract_extractor_symbols(extractor_path: Path) -> dict[str, object]:
    source = extractor_path.read_text(encoding="utf-8")
    cli_flags = set(re.findall(r'add_argument\(\s*"(--[a-z0-9-]+)"', source))
    return {
        "cli_flags": cli_flags,
        "source": source,
    }


def check_enum_consistency(root: Path, report: LintReport, session_info: dict[str, object]) -> None:
    statuses = session_info["statuses"]
    if statuses != EXPECTED_STATUSES:
        report.add_error(
            "skill-core",
            "A1-enum",
            f"session_state.py STATUSES {sorted(statuses or [])} != expected {sorted(EXPECTED_STATUSES)}",
        )
        return

    skill_md = root / "help-me-learn" / "SKILL.md"
    skill_text = skill_md.read_text(encoding="utf-8")
    status_lines = [
        line for line in skill_text.splitlines() if "Outcome evidence statuses" in line
    ]
    if not status_lines:
        report.add_error(
            "skill-core",
            "A1-enum",
            "help-me-learn/SKILL.md is missing an explicit 'Outcome evidence statuses' rule.",
        )
    else:
        found_in_rule = set(re.findall(r"`([a-z-]+)`", status_lines[0]))
        if found_in_rule != statuses:
            report.add_error(
                "skill-core",
                "A1-enum",
                f"help-me-learn/SKILL.md outcome statuses {sorted(found_in_rule)} != session_state.py STATUSES {sorted(statuses)}",
            )

    banned_status_terms = ("attempted-needs-practice", "mastered", "due-for-review")
    for term in banned_status_terms:
        if re.search(rf"`{re.escape(term)}`", skill_text):
            report.add_error(
                "skill-core",
                "A1-enum",
                f"help-me-learn/SKILL.md contains non-canonical status label `{term}`.",
            )

    schema_path = root / "help-me-learn" / "assets" / "state.schema.json"
    if schema_path.exists():
        schema_data = json.loads(schema_path.read_text(encoding="utf-8"))
        schema_statuses = set(
            schema_data.get("$defs", {})
            .get("outcome", {})
            .get("properties", {})
            .get("status", {})
            .get("enum", [])
        )
        if schema_statuses != statuses:
            report.add_error(
                "skill-core",
                "A1-enum",
                f"assets/state.schema.json outcome.status enum {sorted(schema_statuses)} != session_state.py STATUSES {sorted(statuses)}",
            )


def check_links_anchors_and_assets(root: Path, report: LintReport) -> None:
    skill_dir = root / "help-me-learn"
    core_files = [skill_dir / "SKILL.md", *sorted((skill_dir / "references").glob("*.md"))]
    sync_files = [
        skill_dir / "USAGE.md",
        skill_dir / "VALIDATION.md",
        root / "CLAUDE.md",
        root / "AGENT.md",
        root / "README.md",
    ]
    all_files = core_files + sync_files
    anchor_cache: dict[Path, set[str]] = {}

    def get_anchors(path: Path) -> set[str]:
        if path not in anchor_cache:
            anchor_cache[path] = extract_anchors(path)
        return anchor_cache[path]

    for md_path in all_files:
        rel_src = md_path.relative_to(root).as_posix()
        bucket = "repo-sync" if md_path in sync_files else "skill-core"
        if not md_path.exists():
            report.add_error(bucket, "A6-links", f"Required documentation file missing: {rel_src}")
            continue

        raw_text = md_path.read_text(encoding="utf-8")
        if STALE_SCHEMA_RE.search(raw_text):
            report.add_error(
                bucket,
                "A6-stale-link",
                f"{rel_src} still references deleted references/state-schema.md",
            )

        cleaned = strip_code_spans_and_fences(raw_text)
        targets: list[str] = []
        for match in LINK_RE.finditer(cleaned):
            raw_target = match.group(1).strip()
            # Drop optional markdown link title: path "title"
            if raw_target.startswith("<") and ">" in raw_target:
                raw_target = raw_target[1 : raw_target.index(">")]
            else:
                raw_target = raw_target.split()[0]
            targets.append(raw_target)
        for match in HTML_ATTR_RE.finditer(cleaned):
            targets.append(match.group(1).strip())

        src_inside_skill = skill_dir in md_path.parents
        for target in targets:
            if not target or target.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:")):
                continue
            path_part, _, anchor_part = target.partition("#")
            if path_part:
                resolved = (md_path.parent / path_part).resolve()
            else:
                resolved = md_path.resolve()

            if src_inside_skill and skill_dir.resolve() not in resolved.parents and resolved != skill_dir.resolve():
                report.add_error(
                    bucket,
                    "A6-links",
                    f"{rel_src}: relative link '{target}' escapes help-me-learn/ package boundary",
                )
                continue

            if not resolved.exists():
                report.add_error(
                    bucket,
                    "A6-links",
                    f"{rel_src}: broken relative target '{target}'",
                )
                continue

            if anchor_part and resolved.is_file() and resolved.suffix.lower() == ".md":
                anchors = get_anchors(resolved)
                if anchor_part not in anchors:
                    rel_target = resolved.relative_to(root).as_posix()
                    report.add_error(
                        bucket,
                        "A6-anchors",
                        f"{rel_src}: anchor '#{anchor_part}' not found in {rel_target}",
                    )

    # Asset inventory check
    assets_dir = skill_dir / "assets"
    actual_assets = {
        p.name for p in assets_dir.iterdir() if p.is_file() and not p.name.startswith(".")
    }
    combined_core_text = "\n".join(
        p.read_text(encoding="utf-8") for p in core_files if p.exists()
    )
    referenced_in_core = set(re.findall(r"assets/([A-Za-z0-9._-]+)", combined_core_text))

    for asset_name in sorted(actual_assets):
        if asset_name not in referenced_in_core:
            report.add_error(
                "skill-core",
                "A6-assets",
                f"help-me-learn/assets/{asset_name} is not referenced in SKILL.md or references/*.md",
            )

    skill_text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    for asset_name in sorted(set(re.findall(r"assets/([A-Za-z0-9._-]+)", skill_text))):
        if not (assets_dir / asset_name).is_file():
            report.add_error(
                "skill-core",
                "A6-assets",
                f"SKILL.md references missing asset help-me-learn/assets/{asset_name}",
            )


def check_runtime_hygiene(root: Path, report: LintReport) -> None:
    skill_dir = root / "help-me-learn"
    runtime_files = [skill_dir / "SKILL.md", *sorted((skill_dir / "references").glob("*.md"))]
    for md_path in runtime_files:
        rel = md_path.relative_to(root).as_posix()
        for lineno, line in enumerate(md_path.read_text(encoding="utf-8").splitlines(), start=1):
            match = STALE_PHASE_RE.search(line)
            if match:
                report.add_error(
                    "skill-core",
                    "A9-hygiene",
                    f"{rel}:{lineno}: runtime doc contains development-history term '{match.group(0)}'",
                )


def check_evidence_provenance(root: Path, report: LintReport) -> None:
    evidence_path = root / "help-me-learn" / "references" / "evidence-and-adaptation.md"
    lines = evidence_path.read_text(encoding="utf-8").splitlines()
    in_section = False
    bullets: list[tuple[int, list[str]]] = []
    current_start: int | None = None
    current_lines: list[str] = []

    for lineno, line in enumerate(lines, start=1):
        if line.startswith("## Verified evidence additions"):
            in_section = True
            continue
        if in_section and line.startswith("## "):
            break
        if not in_section:
            continue
        if line.startswith("- "):
            if current_start is not None:
                bullets.append((current_start, current_lines))
            current_start = lineno
            current_lines = [line]
        elif current_start is not None:
            current_lines.append(line)

    if current_start is not None:
        bullets.append((current_start, current_lines))

    if not bullets:
        report.add_error(
            "skill-core",
            "F1-provenance",
            "No bullet entries found under '## Verified evidence additions' in references/evidence-and-adaptation.md",
        )
        return

    for start_line, block_lines in bullets:
        block_text = "\n".join(block_lines)
        if not URL_RE.search(block_text):
            title = block_lines[0].strip()
            report.add_error(
                "skill-core",
                "F1-provenance",
                f"evidence-and-adaptation.md:{start_line}: bullet missing http(s) URL/DOI: {title}",
            )


def check_word_budgets_and_duplicates(root: Path, report: LintReport) -> None:
    skill_dir = root / "help-me-learn"
    all_md = sorted(skill_dir.rglob("*.md"))
    for md_path in all_md:
        rel = md_path.relative_to(root).as_posix()
        words = len(md_path.read_text(encoding="utf-8").split())
        cap_note = ""
        if md_path == skill_dir / "SKILL.md":
            cap_note = f"cap {SKILL_MD_MAX_WORDS}"
            if words > SKILL_MD_MAX_WORDS:
                report.add_error(
                    "skill-core",
                    "G1-budget",
                    f"{rel}: {words} words exceeds SKILL.md cap of {SKILL_MD_MAX_WORDS}",
                )
        elif md_path.parent == skill_dir / "references":
            cap_note = f"cap {REFERENCE_MD_MAX_WORDS}"
            if words > REFERENCE_MD_MAX_WORDS:
                report.add_error(
                    "skill-core",
                    "G1-budget",
                    f"{rel}: {words} words exceeds reference cap of {REFERENCE_MD_MAX_WORDS}",
                )
        report.word_counts.append((rel, words, cap_note))

    # Duplicate non-trivial multi-line paragraph scan across SKILL.md and references/*.md
    core_files = [skill_dir / "SKILL.md", *sorted((skill_dir / "references").glob("*.md"))]
    seen_paragraphs: dict[str, list[str]] = defaultdict(list)

    for md_path in core_files:
        rel = md_path.relative_to(root).as_posix()
        text = strip_frontmatter(md_path.read_text(encoding="utf-8"))
        text = FENCED_CODE_RE.sub("", text)
        for block in re.split(r"\r?\n\s*\r?\n", text):
            raw_lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
            if len(raw_lines) < 2:
                continue
            if all(ln.startswith("#") or ln.startswith("|") for ln in raw_lines):
                continue
            normalized = " ".join(raw_lines)
            if len(normalized) < 120 or len(normalized.split()) < 20:
                continue
            seen_paragraphs[normalized].append(rel)

    for paragraph, locations in seen_paragraphs.items():
        if len(locations) > 1:
            preview = paragraph[:80] + "..."
            report.add_error(
                "skill-core",
                "G2-duplicate",
                f"Duplicate multi-line paragraph across {', '.join(locations)}: \"{preview}\"",
            )


def check_script_alignment(
    root: Path,
    report: LintReport,
    session_info: dict[str, object],
    extractor_info: dict[str, object],
) -> None:
    refs_dir = root / "help-me-learn" / "references"
    state_commands_text = (refs_dir / "state-commands.md").read_text(encoding="utf-8")
    state_fields_text = (refs_dir / "state-fields.md").read_text(encoding="utf-8")
    readiness_text = (refs_dir / "readiness-repair-due.md").read_text(encoding="utf-8")
    extraction_text = (refs_dir / "extraction-schema.md").read_text(encoding="utf-8")

    session_src = str(session_info["source"])
    extractor_src = str(extractor_info["source"])
    session_cmds = set(session_info["subcommands"])  # type: ignore[arg-type]
    session_flags = set(session_info["cli_flags"])  # type: ignore[arg-type]
    extractor_flags = set(extractor_info["cli_flags"])  # type: ignore[arg-type]

    # 1. Verify required session_state.py CLI commands exist in script AND are documented in state-commands/readiness-repair-due
    combined_cmd_docs = state_commands_text + "\n" + readiness_text
    for cmd in ("schedule", "due", "migrate", "unlock"):
        if cmd not in session_cmds:
            report.add_error(
                "skill-core",
                "script-align",
                f"session_state.py is missing expected CLI subcommand '{cmd}'",
            )
            continue
        cmd_pattern = re.compile(
            rf"(?:session_state\.py[\"']?\s+{re.escape(cmd)}\b|`{re.escape(cmd)}`)"
        )
        if not cmd_pattern.search(combined_cmd_docs):
            report.add_error(
                "skill-core",
                "script-align",
                f"session_state.py subcommand '{cmd}' is not documented in references/state-commands.md or references/readiness-repair-due.md",
            )

    # 2. Verify required session_state.py CLI flags exist in script AND are documented
    for flag in ("--include-keys", "--auto-schedule", "--break-lock"):
        if flag not in session_flags:
            report.add_error(
                "skill-core",
                "script-align",
                f"session_state.py is missing expected CLI flag '{flag}'",
            )
            continue
        if flag not in combined_cmd_docs:
            report.add_error(
                "skill-core",
                "script-align",
                f"session_state.py flag '{flag}' is not documented in references/state-commands.md or references/readiness-repair-due.md",
            )

    # 3. Verify extract_resource.py --out and block_sha256 match references/extraction-schema.md
    if "--out" not in extractor_flags:
        report.add_error(
            "skill-core",
            "script-align",
            "extract_resource.py is missing expected CLI flag '--out'",
        )
    elif "--out" not in extraction_text:
        report.add_error(
            "skill-core",
            "script-align",
            "extract_resource.py flag '--out' is not documented in references/extraction-schema.md",
        )

    if '"block_sha256"' not in extractor_src:
        report.add_error(
            "skill-core",
            "script-align",
            "extract_resource.py does not emit 'block_sha256'",
        )
    elif "block_sha256" not in extraction_text:
        report.add_error(
            "skill-core",
            "script-align",
            "'block_sha256' is not documented in references/extraction-schema.md",
        )

    # 4. Verify session_state.py schema/output symbols: result, unscheduled_outcomes, bloom_warnings
    if '"result"' not in session_src:
        report.add_error(
            "skill-core",
            "script-align",
            "session_state.py does not validate attempt 'result'",
        )
    elif not re.search(r"`result`", state_fields_text):
        report.add_error(
            "skill-core",
            "script-align",
            "session_state.py validated attempt field 'result' is not documented in references/state-fields.md",
        )

    for symbol in ("unscheduled_outcomes", "bloom_warnings"):
        if f'"{symbol}"' not in session_src:
            report.add_error(
                "skill-core",
                "script-align",
                f"session_state.py does not emit '{symbol}'",
            )
        elif symbol not in readiness_text:
            report.add_error(
                "skill-core",
                "script-align",
                f"session_state.py output field '{symbol}' is not documented in references/readiness-repair-due.md",
            )


def run_lint(root: Path) -> LintReport:
    report = LintReport()
    session_info = extract_session_state_symbols(root / "help-me-learn" / "scripts" / "session_state.py")
    extractor_info = extract_extractor_symbols(root / "help-me-learn" / "scripts" / "extract_resource.py")

    check_enum_consistency(root, report, session_info)
    check_links_anchors_and_assets(root, report)
    check_runtime_hygiene(root, report)
    check_evidence_provenance(root, report)
    check_word_budgets_and_duplicates(root, report)
    check_script_alignment(root, report, session_info, extractor_info)
    return report


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repository root containing help-me-learn/",
    )
    args = parser.parse_args()
    root = args.root.resolve()
    report = run_lint(root)

    print("== Word counts (help-me-learn/) ==")
    for rel, words, cap_note in report.word_counts:
        suffix = f" ({cap_note})" if cap_note else ""
        print(f"  {rel}: {words} words{suffix}")

    if report.core_errors:
        print(f"\n== Skill-core failures ({len(report.core_errors)}) ==")
        for err in report.core_errors:
            print(f"  FAIL: {err}")
    else:
        print("\n== Skill-core failures (0) ==")

    if report.sync_errors:
        print(f"\n== Repo-sync doc failures ({len(report.sync_errors)}) ==")
        for err in report.sync_errors:
            print(f"  FAIL: {err}")
    else:
        print("\n== Repo-sync doc failures (0) ==")

    if report.warnings:
        print(f"\n== Warnings ({len(report.warnings)}) ==")
        for warn in report.warnings:
            print(f"  WARN: {warn}")

    total_errors = len(report.core_errors) + len(report.sync_errors)
    print(f"\nSummary: {total_errors} error(s) ({len(report.core_errors)} skill-core, {len(report.sync_errors)} repo-sync).")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
