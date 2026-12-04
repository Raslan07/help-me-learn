"""Validate and atomically save explicit, versioned learner-state files."""

import argparse
from contextlib import contextmanager
import copy
import ctypes
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


HELPER_VERSION = "1.2.0"
SKILL_ROOT = Path(__file__).resolve().parents[1]
STATUSES = {"unassessed", "needs-practice", "demonstrated-with-help", "demonstrated-independently"}
PHASES = {"intake", "learning", "assessment", "review", "paused", "complete"}
ASSISTANCE_RANK = {"none": 0, "hint": 1, "solution": 2}
FADING_STEPS = ("worked", "faded", "independent")
BLOOM_LEVELS = ("understand", "apply", "analyze", "evaluate", "create")
HIGHER_BLOOM_LEVELS = {"analyze", "evaluate", "create"}
REVIEW_LADDER_DAYS = (1, 4, 14, 45)
LOCK_MAX_AGE_SECONDS = 300
REDACTED_VALUE = "[REDACTED]"

SECRET_PATTERNS = (
    ("api-key-sk", re.compile(r"\bsk-[A-Za-z0-9_-]{12,}")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_-]{8,}")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{8,}\b")),
    ("bearer-token", re.compile(r"\bBearer\s+[A-Za-z0-9._\-+/=]{8,}")),
    ("private-key", re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def string(value, where, nonempty=False):
    require(isinstance(value, str), f"{where} must be a string")
    require(not nonempty or bool(value.strip()), f"{where} must not be empty")


def iso_date(value, where):
    string(value, where, True)
    require(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)), f"{where} must be YYYY-MM-DD")
    return date.fromisoformat(value)


def parse_version(value, where):
    string(value, where, True)
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", value)
    require(bool(match), f"{where} must be semantic version X.Y.Z")
    return tuple(int(part) for part in match.groups())


def canonical_criteria_sha(criteria):
    payload = json.dumps(criteria, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def validate_criteria(criteria):
    fields(criteria, ["core_insight", "accepted", "partial_boundary", "misconceptions"], "question.criteria")
    string(criteria["core_insight"], "question.criteria.core_insight", True)
    string(criteria["partial_boundary"], "question.criteria.partial_boundary")
    for list_key in ("accepted", "misconceptions"):
        items = criteria[list_key]
        require(isinstance(items, list), f"question.criteria.{list_key} must be a list")
        for item in items:
            string(item, f"question.criteria.{list_key}[]", True)


def validate_sha256(value, where):
    require(isinstance(value, str) and bool(re.fullmatch(r"[0-9a-f]{64}", value)),
            f"{where} must be a 64-character lowercase hex SHA-256")


def fields(obj, names, where):
    require(isinstance(obj, dict), f"{where} must be an object")
    require(set(names) <= obj.keys(), f"{where} missing fields: {sorted(set(names) - obj.keys())}")


def records(items, where):
    require(isinstance(items, list), f"{where} must be a list")
    result = {}
    for item in items:
        fields(item, ["id"], where)
        string(item["id"], f"{where}.id", True)
        require(item["id"] not in result, f"duplicate {where} id: {item['id']}")
        result[item["id"]] = item
    return result


def prerequisite_order(outcomes):
    """Validate optional edges and return dependencies before their dependents."""
    graph = {}
    for oid, (_, outcome) in outcomes.items():
        dependencies = outcome.get("prerequisite_outcome_ids", [])
        require(isinstance(dependencies, list), f"{oid}.prerequisite_outcome_ids must be a list")
        seen = set()
        for dependency in dependencies:
            require(isinstance(dependency, str) and dependency in outcomes,
                    f"unknown prerequisite for {oid}: {dependency}")
            require(dependency != oid, f"prerequisite cycle: {oid} -> {oid}")
            require(dependency not in seen, f"duplicate prerequisite for {oid}: {dependency}")
            seen.add(dependency)
        graph[oid] = dependencies

    order, completed, active = [], set(), set()
    for root in graph:
        if root in completed:
            continue
        stack = [(root, iter(graph[root]))]
        active.add(root)
        while stack:
            oid, children = stack[-1]
            dependency = next(children, None)
            if dependency is None:
                stack.pop()
                active.remove(oid)
                completed.add(oid)
                order.append(oid)
            elif dependency in active:
                path = [entry[0] for entry in stack]
                cycle = path[path.index(dependency):] + [dependency]
                raise ValueError(f"prerequisite cycle: {' -> '.join(cycle)}")
            elif dependency not in completed:
                active.add(dependency)
                stack.append((dependency, iter(graph[dependency])))
    return order


def resolve_target_date(state, target_date=None):
    if target_date is not None:
        return iso_date(target_date, "date")
    tz_name = state.get("preferences", {}).get("timezone")
    if tz_name:
        try:
            tz = ZoneInfo(tz_name)
        except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
            raise ValueError(f"invalid preferences.timezone: {tz_name}") from exc
    else:
        tz = timezone.utc
    return datetime.now(tz).date()


def validate(state, allow_unscheduled_failed_retrieval=False):
    fields(state, ["schema_version", "revision", "topic", "goal", "language", "position",
                   "sources", "chapters", "questions", "attempts", "preferences", "next_action"], "state")
    require(type(state["schema_version"]) is int and state["schema_version"] == 1,
            "unsupported schema_version; preserve the file and migrate explicitly")
    require(type(state["revision"]) is int and state["revision"] >= 0, "revision must be a nonnegative integer")
    if "course_id" in state:
        string(state["course_id"], "course_id", True)
    if "min_helper_version" in state:
        required_ver = parse_version(state["min_helper_version"], "min_helper_version")
        current_ver = parse_version(HELPER_VERSION, "HELPER_VERSION")
        require(required_ver <= current_ver,
                f"state requires helper >= {state['min_helper_version']}, current is {HELPER_VERSION}")
    if "validation" in state:
        require(state["validation"] in ("validated", "unvalidated"), "invalid validation status")
    for key in ("topic", "goal", "language", "next_action"):
        string(state[key], key)
    require(isinstance(state["preferences"], dict), "preferences must be an object")
    for key, value in state["preferences"].items():
        string(value, f"preferences.{key}")
    if "confidence_prompts" in state["preferences"]:
        require(state["preferences"]["confidence_prompts"] in ("on", "off"),
                "preferences.confidence_prompts must be 'on' or 'off'")
    if "timezone" in state["preferences"]:
        tz_name = state["preferences"]["timezone"]
        string(tz_name, "preferences.timezone", True)
        try:
            ZoneInfo(tz_name)
        except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
            raise ValueError(f"invalid preferences.timezone: {tz_name}") from exc

    sources = records(state["sources"], "sources")
    for source in sources.values():
        fields(source, ["title", "location", "status", "locators", "limitations"], "source")
        for key in ("title", "location", "limitations"):
            string(source[key], f"source.{key}")
        require(source["status"] in ("listed", "partial", "read", "unavailable"), "invalid source status")
        require(isinstance(source["locators"], list), "source.locators must be a list")
        for locator in source["locators"]:
            string(locator, "source locator", True)

    chapters = records(state["chapters"], "chapters")
    all_outcomes = {}
    units_by_chapter = {}
    for cid, chapter in chapters.items():
        fields(chapter, ["title", "source_ids", "units", "outcomes"], "chapter")
        string(chapter["title"], "chapter.title", True)
        require(isinstance(chapter["source_ids"], list), "chapter.source_ids must be a list")
        for sid in chapter["source_ids"]:
            require(isinstance(sid, str) and sid in sources, f"unknown source: {sid}")
        units = records(chapter["units"], "units")
        for unit in units.values():
            fields(unit, ["title"], "unit")
            string(unit["title"], "unit.title", True)
        units_by_chapter[cid] = units
        for oid, outcome in records(chapter["outcomes"], "outcomes").items():
            require(oid not in all_outcomes, f"outcome id must be globally unique: {oid}")
            fields(outcome, ["description", "status", "evidence_attempt_ids"], "outcome")
            string(outcome["description"], "outcome.description", True)
            require(isinstance(outcome["status"], str) and outcome["status"] in STATUSES, "invalid outcome status")
            require(isinstance(outcome["evidence_attempt_ids"], list), "evidence_attempt_ids must be a list")
            if "bloom_level" in outcome:
                require(isinstance(outcome["bloom_level"], str) and outcome["bloom_level"] in BLOOM_LEVELS,
                        "invalid outcome.bloom_level")
            all_outcomes[oid] = (cid, outcome)

    prerequisite_order(all_outcomes)

    questions = records(state["questions"], "questions")
    for question in questions.values():
        fields(question, ["chapter_id", "outcome_ids", "prompt"], "question")
        cid = question["chapter_id"]
        require(isinstance(cid, str) and cid in chapters, "unknown question chapter")
        string(question["prompt"], "question.prompt", True)
        require(isinstance(question["outcome_ids"], list) and question["outcome_ids"], "question needs outcome_ids")
        for oid in question["outcome_ids"]:
            require(isinstance(oid, str) and oid in all_outcomes and all_outcomes[oid][0] == cid,
                    f"question outcome not in its chapter: {oid}")
        if "criteria" in question:
            validate_criteria(question["criteria"])
            if "criteria_sha" in question:
                validate_sha256(question["criteria_sha"], "question.criteria_sha")
                require(question["criteria_sha"] == canonical_criteria_sha(question["criteria"]),
                        "question.criteria_sha does not match canonical SHA-256 of question.criteria")
        elif "criteria_sha" in question:
            validate_sha256(question["criteria_sha"], "question.criteria_sha")

    attempts = records(state["attempts"], "attempts")
    assisted_before_attempt = {}
    had_assisted_on_question = set()
    latest_attempt_by_outcome = {}
    for attempt in state["attempts"]:
        fields(attempt, ["question_id", "answer", "assistance", "feedback", "kind"], "attempt")
        qid = attempt["question_id"]
        require(isinstance(qid, str) and qid in questions, "unknown attempt question")
        for key in ("answer", "feedback"):
            string(attempt[key], f"attempt.{key}")
        require(attempt["assistance"] in ("none", "hint", "solution"), "invalid assistance")
        require(attempt["kind"] in ("practice", "chapter-check", "retry", "delayed-retrieval", "repair"), "invalid attempt kind")
        if attempt["kind"] == "delayed-retrieval":
            string(attempt.get("date"), "delayed-retrieval.date", True)
            iso_date(attempt["date"], "delayed-retrieval.date")
        elif "date" in attempt:
            iso_date(attempt["date"], "attempt.date")
        if "confidence" in attempt:
            require(type(attempt["confidence"]) is int and 1 <= attempt["confidence"] <= 5,
                    "attempt.confidence must be an integer 1..5")
        if "fading_step" in attempt:
            require(isinstance(attempt["fading_step"], str) and attempt["fading_step"] in FADING_STEPS,
                    "invalid attempt.fading_step")
        if "next_review_date" in attempt:
            iso_date(attempt["next_review_date"], "attempt.next_review_date")
        if "result" in attempt:
            require(attempt["result"] in ("pass", "fail"), "attempt.result must be 'pass' or 'fail'")
        if "criteria_sha" in attempt:
            validate_sha256(attempt["criteria_sha"], "attempt.criteria_sha")

        aid = attempt["id"]
        assisted_before_attempt[aid] = qid in had_assisted_on_question
        if attempt["assistance"] != "none" or attempt.get("fading_step") in ("worked", "faded"):
            had_assisted_on_question.add(qid)
        for oid in questions[qid]["outcome_ids"]:
            latest_attempt_by_outcome[oid] = attempt

    for oid, (_, outcome) in all_outcomes.items():
        evidence = outcome["evidence_attempt_ids"]
        for aid in evidence:
            require(isinstance(aid, str) and aid in attempts, f"unknown evidence attempt: {aid}")
            require(oid in questions[attempts[aid]["question_id"]]["outcome_ids"], "evidence does not assess this outcome")
        if outcome["status"] != "unassessed":
            require(bool(evidence), "assessed outcome requires evidence")
        if outcome["status"] == "demonstrated-independently":
            require(any(
                attempts[aid]["assistance"] == "none"
                and attempts[aid].get("fading_step") in (None, "independent")
                and attempts[aid].get("result") != "fail"
                and not assisted_before_attempt[aid]
                for aid in evidence
            ), "independent outcome needs at least one unassisted independent attempt on a fresh question with no earlier assisted attempt")
        latest = latest_attempt_by_outcome.get(oid)
        if not allow_unscheduled_failed_retrieval and latest is not None and latest.get("result") == "fail":
            if latest["kind"] == "delayed-retrieval" or latest["id"] in evidence:
                require(outcome["status"] == "needs-practice",
                        f"failed attempt '{latest['id']}' requires outcome '{oid}' status to be 'needs-practice'")
                require(latest["id"] in evidence,
                        f"failed attempt '{latest['id']}' must be recorded in '{oid}'.evidence_attempt_ids")

    position = state["position"]
    fields(position, ["chapter_id", "unit_id", "phase", "question_id"], "position")
    require(isinstance(position["phase"], str) and position["phase"] in PHASES, "invalid position.phase")
    cid, uid, qid = (position[k] for k in ("chapter_id", "unit_id", "question_id"))
    require(cid is None or isinstance(cid, str) and cid in chapters, "unknown position chapter")
    require(uid is None or isinstance(uid, str) and cid is not None and uid in units_by_chapter[cid], "unknown position unit")
    require(qid is None or isinstance(qid, str) and qid in questions and questions[qid]["chapter_id"] == cid,
            "position question does not belong to current chapter")
    if "assistance" in position:
        require(position["assistance"] in ("none", "hint", "solution"), "invalid position assistance")
    if "hints" in position:
        require(isinstance(position["hints"], list), "position.hints must be a list")
        for hint in position["hints"]:
            string(hint, "position hint")
    if qid is None:
        require(position.get("assistance", "none") == "none",
                "position.assistance must reset to 'none' when question_id is null")
        require(not position.get("hints"), "position.hints must be empty when question_id is null")
    return state


def learning_graph(state, chapter_id):
    validate(state)
    chapters = {chapter["id"]: chapter for chapter in state["chapters"]}
    require(chapter_id in chapters, f"unknown chapter: {chapter_id}")
    outcomes = {outcome["id"]: (chapter["id"], outcome)
                for chapter in state["chapters"] for outcome in chapter["outcomes"]}
    return chapters, outcomes, prerequisite_order(outcomes)


def dependency_closure(outcomes, roots):
    visited, pending = set(), list(roots)
    while pending:
        oid = pending.pop()
        if oid not in visited:
            visited.add(oid)
            pending.extend(outcomes[oid][1].get("prerequisite_outcome_ids", []))
    return visited


def readiness(state, chapter_id):
    """Report declared prerequisite evidence without changing learner progress."""
    chapters, outcomes, order = learning_graph(state, chapter_id)
    details, required, bloom_warnings = [], set(), []
    for outcome in chapters[chapter_id]["outcomes"]:
        direct = outcome.get("prerequisite_outcome_ids", [])
        dependencies = dependency_closure(outcomes, direct)
        required.update(dependencies)
        ordered_deps = [oid for oid in order if oid in dependencies]
        details.append({"id": outcome["id"], "description": outcome["description"],
                        "prerequisites": direct,
                        "status": {oid: outcomes[oid][1]["status"] for oid in direct},
                        "transitive_prerequisites": ordered_deps})
        outcome_bloom = outcome.get("bloom_level")
        if outcome_bloom in HIGHER_BLOOM_LEVELS:
            for dep_oid in ordered_deps:
                dep_owner, dep_outcome = outcomes[dep_oid]
                dep_bloom = dep_outcome.get("bloom_level")
                if dep_bloom is None or dep_bloom == "understand":
                    bloom_warnings.append({
                        "outcome_id": outcome["id"],
                        "outcome_bloom_level": outcome_bloom,
                        "prerequisite_outcome_id": dep_oid,
                        "prerequisite_chapter_id": dep_owner,
                        "prerequisite_bloom_level": dep_bloom,
                        "message": (
                            f"Outcome '{outcome['id']}' ({outcome_bloom}) depends on '{dep_oid}' "
                            f"with bloom_level '{dep_bloom or 'unspecified'}'; verify applied/transfer readiness."
                        ),
                    })
    gaps = []
    for oid in order:
        owner, outcome = outcomes[oid]
        if oid in required and outcome["status"] != "demonstrated-independently":
            gaps.append({"outcome_id": oid, "chapter_id": owner,
                         "description": outcome["description"], "current_status": outcome["status"],
                         "repair_suggestion": f"Try one fresh explanation or application of '{outcome['description']}' from {chapters[owner]['title']}; check it without hints."})
    return {"chapter_id": chapter_id, "chapter_title": chapters[chapter_id]["title"],
            "readiness": "not_ready" if gaps else "ready",
            "details": {"outcomes": details, "gaps": gaps, "bloom_warnings": bloom_warnings}}


def repair(state, chapter_id, generate=False):
    """Draft generic prompts for recorded gaps; the teaching agent reviews them."""
    chapters, outcomes, order = learning_graph(state, chapter_id)
    relevant = dependency_closure(outcomes, [outcome["id"] for outcome in chapters[chapter_id]["outcomes"]])
    used_ids = {question["id"] for question in state["questions"]}
    gaps = []
    for oid in order:
        owner, outcome = outcomes[oid]
        if oid not in relevant or outcome["status"] != "needs-practice":
            continue
        gap = {"outcome_id": oid, "chapter_id": owner,
               "description": outcome["description"], "status": outcome["status"]}
        if generate:
            base, suffix = f"repair-{oid}", 1
            qid = base
            while qid in used_ids:
                qid = f"{base}-{suffix}"
                suffix += 1
            used_ids.add(qid)
            gap["suggested_repair_question"] = {
                "id": qid, "chapter_id": owner, "outcome_ids": [oid], "type": "explanation",
                "prompt": f"For this learning goal: '{outcome['description']}', explain the key idea in your own words and give one brief example.",
                "kind": "repair", "requires_agent_review": True}
        gaps.append(gap)
    return {"chapter_id": chapter_id, "chapter_title": chapters[chapter_id]["title"], "gaps": gaps}


def due(state, target_date=None):
    """Partition outcomes with evidence into due, scheduled, and unscheduled queues."""
    validate(state)
    target_dt = resolve_target_date(state, target_date)

    questions = {question["id"]: question for question in state["questions"]}
    latest_attempt = {}
    for attempt in state["attempts"]:
        for oid in questions[attempt["question_id"]]["outcome_ids"]:
            latest_attempt[oid] = attempt

    due_outcomes = []
    scheduled_outcomes = []
    unscheduled_outcomes = []
    for chapter in state["chapters"]:
        for outcome in chapter["outcomes"]:
            oid = outcome["id"]
            latest = latest_attempt.get(oid)
            has_evidence = bool(outcome["evidence_attempt_ids"]) or latest is not None
            if not has_evidence:
                continue
            base_item = {
                "outcome_id": oid,
                "chapter_id": chapter["id"],
                "chapter_title": chapter["title"],
                "description": outcome["description"],
                "status": outcome["status"],
            }
            if "bloom_level" in outcome:
                base_item["bloom_level"] = outcome["bloom_level"]
            if latest is None or "next_review_date" not in latest:
                unscheduled_item = dict(base_item, reason="latest attempt has no next_review_date")
                if latest is not None:
                    unscheduled_item["attempt_id"] = latest["id"]
                unscheduled_outcomes.append(unscheduled_item)
                continue

            review_str = latest["next_review_date"]
            review_dt = iso_date(review_str, "attempt.next_review_date")
            base_item["attempt_id"] = latest["id"]
            base_item["next_review_date"] = review_str
            if review_dt <= target_dt:
                base_item["days_since_due"] = (target_dt - review_dt).days
                due_outcomes.append(base_item)
            else:
                base_item["days_until_due"] = (review_dt - target_dt).days
                scheduled_outcomes.append(base_item)

    due_outcomes.sort(key=lambda item: (item["next_review_date"], item["chapter_id"], item["outcome_id"]))
    scheduled_outcomes.sort(key=lambda item: (item["next_review_date"], item["chapter_id"], item["outcome_id"]))
    unscheduled_outcomes.sort(key=lambda item: (item["chapter_id"], item["outcome_id"]))
    return {
        "target_date": target_dt.isoformat(),
        "due_outcomes": due_outcomes,
        "scheduled_outcomes": scheduled_outcomes,
        "unscheduled_outcomes": unscheduled_outcomes,
        "recommended_session_cap_note": (
            "Cap spaced-retrieval review items at <= 30% of the current session budget "
            "so review does not crowd out new study."
        ),
    }


def _compute_outcome_interval_days(outcome, outcome_attempts, assisted_before_attempt):
    """Compute next review interval in days from an outcome's attempt history."""
    consecutive_independent = 0
    latest_idx = len(outcome_attempts) - 1
    classification = "fail"
    for idx, att in enumerate(outcome_attempts):
        is_latest = idx == latest_idx
        result = att.get("result")
        is_independent = (
            att["assistance"] == "none"
            and att.get("fading_step") in (None, "independent")
            and not assisted_before_attempt[att["id"]]
        )
        if result == "fail":
            consecutive_independent = 0
            classification = "fail"
        elif result == "pass":
            if is_independent:
                consecutive_independent += 1
                classification = "independent"
            else:
                consecutive_independent = 0
                classification = "with-help"
        else:
            if is_latest:
                if outcome["status"] == "needs-practice":
                    consecutive_independent = 0
                    classification = "fail"
                elif outcome["status"] == "demonstrated-with-help":
                    consecutive_independent = 0
                    classification = "with-help"
                elif outcome["status"] == "demonstrated-independently" and is_independent:
                    consecutive_independent += 1
                    classification = "independent"
                else:
                    consecutive_independent = 0
                    classification = "with-help" if outcome["status"] == "demonstrated-with-help" else "fail"
            else:
                if att["kind"] == "delayed-retrieval":
                    if is_independent:
                        consecutive_independent += 1
                        classification = "independent"
                    else:
                        consecutive_independent = 0
                        classification = "with-help"
                elif att["id"] not in outcome["evidence_attempt_ids"]:
                    consecutive_independent = 0
                    classification = "fail"
                elif is_independent:
                    consecutive_independent += 1
                    classification = "independent"
                else:
                    consecutive_independent = 0
                    classification = "with-help"
    if classification == "independent" and consecutive_independent > 0:
        ladder_idx = min(consecutive_independent - 1, len(REVIEW_LADDER_DAYS) - 1)
        return REVIEW_LADDER_DAYS[ladder_idx], consecutive_independent, classification
    return 1, 0, classification


def schedule_state(state, target_date=None, only_attempt_ids=None):
    """Apply failed delayed-retrieval semantics and compute deterministic next_review_date."""
    validate(state, allow_unscheduled_failed_retrieval=True)
    candidate = copy.deepcopy(state)
    superseded = {att["supersedes_attempt_id"] for att in candidate["attempts"] if "supersedes_attempt_id" in att}
    questions = {q["id"]: q for q in candidate["questions"]}

    assisted_before = {}
    had_assisted = set()
    attempts_by_outcome = {}
    for att in candidate["attempts"]:
        qid = att["question_id"]
        aid = att["id"]
        assisted_before[aid] = qid in had_assisted
        if att["assistance"] != "none" or att.get("fading_step") in ("worked", "faded"):
            had_assisted.add(qid)
        if aid in superseded:
            continue
        for oid in questions[qid]["outcome_ids"]:
            attempts_by_outcome.setdefault(oid, []).append(att)

    default_dt = resolve_target_date(candidate, target_date)
    scheduled_items = []
    changed = False

    for chapter in candidate["chapters"]:
        for outcome in chapter["outcomes"]:
            oid = outcome["id"]
            att_list = attempts_by_outcome.get(oid, [])
            if not att_list:
                continue
            latest = att_list[-1]
            if only_attempt_ids is not None and latest["id"] not in only_attempt_ids:
                continue
            has_evidence = bool(outcome["evidence_attempt_ids"]) or latest.get("result") in ("pass", "fail")
            if not has_evidence and outcome["status"] == "unassessed":
                continue

            if latest["kind"] == "delayed-retrieval" and latest.get("result") == "fail":
                if outcome["status"] != "needs-practice":
                    outcome["status"] = "needs-practice"
                    changed = True
                if latest["id"] not in outcome["evidence_attempt_ids"]:
                    outcome["evidence_attempt_ids"].append(latest["id"])
                    changed = True

            if target_date is not None:
                base_dt = default_dt
            elif "date" in latest:
                base_dt = iso_date(latest["date"], "attempt.date")
            else:
                base_dt = default_dt

            interval_days, streak, classification = _compute_outcome_interval_days(
                outcome, att_list, assisted_before
            )
            next_date = (base_dt + timedelta(days=interval_days)).isoformat()
            if only_attempt_ids is None or "next_review_date" not in latest:
                if latest.get("next_review_date") != next_date:
                    latest["next_review_date"] = next_date
                    changed = True
            scheduled_items.append({
                "outcome_id": oid,
                "attempt_id": latest["id"],
                "classification": classification,
                "consecutive_independent_passes": streak,
                "interval_days": interval_days,
                "next_review_date": latest["next_review_date"],
            })

    validate(candidate)
    return candidate, scheduled_items, changed


def show_state(state, include_keys=False):
    if include_keys:
        return state
    redacted = copy.deepcopy(state)
    for question in redacted["questions"]:
        for secret_field in ("criteria", "answer", "key"):
            if secret_field in question:
                question[secret_field] = REDACTED_VALUE
    return redacted


def scan_attempt_secrets(state):
    warnings = []
    seen = set()
    for attempt in state["attempts"]:
        answer = attempt["answer"]
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(answer):
                key = (attempt["id"], label)
                if key not in seen:
                    seen.add(key)
                    warnings.append(
                        f"Potential credential pattern ({label}) in attempt '{attempt['id']}' answer; avoid persisting pasted secrets."
                    )
    return warnings


def check_init_path(path):
    target = Path(path).resolve()
    if target == SKILL_ROOT or target.is_relative_to(SKILL_ROOT):
        raise ValueError(f"refusing to initialize learner state inside skill folder: {SKILL_ROOT}")
    warnings = []
    repo_root = None
    for ancestor in target.parents:
        if (ancestor / ".git").exists():
            repo_root = ancestor
            break
    if repo_root is not None:
        is_ignored = False
        try:
            proc = subprocess.run(
                ["git", "-C", str(repo_root), "check-ignore", "-q", str(target)],
                capture_output=True,
                text=True,
            )
            is_ignored = proc.returncode == 0
        except OSError:
            is_ignored = False
        if not is_ignored:
            warnings.append(
                f"Target '{target}' is inside git repository '{repo_root}' and not gitignored; keep learner state outside project repos or add it to .gitignore."
            )
    return warnings


def reject_constant(value):
    raise ValueError(f"non-JSON numeric constant: {value}")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json_state(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        return json.load(stream, object_pairs_hook=unique_object, parse_constant=reject_constant)


def read_state(path):
    return validate(load_json_state(path))


def pid_is_alive(pid):
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            ERROR_ACCESS_DENIED = 5
            return ctypes.GetLastError() == ERROR_ACCESS_DENIED
        try:
            exit_code = ctypes.c_ulong()
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return exit_code.value == STILL_ACTIVE
            return True
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _validate_break_lock(lock, lock_max_age):
    if not lock.exists():
        return False
    raw = lock.read_text(encoding="utf-8").strip()
    now = datetime.now(timezone.utc)
    if not raw:
        age = max(0.0, now.timestamp() - lock.stat().st_mtime)
        require(age > lock_max_age,
                f"refusing to break lock: lock age {int(age)}s does not exceed {lock_max_age}s threshold")
        return True
    try:
        meta = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"refusing to break unreadable lock file: {lock}") from exc
    require(isinstance(meta, dict), f"invalid lock metadata in {lock}")
    ts = meta.get("timestamp")
    string(ts, "lock.timestamp", True)
    lock_dt = datetime.fromisoformat(ts)
    if lock_dt.tzinfo is None:
        lock_dt = lock_dt.replace(tzinfo=timezone.utc)
    age = (now - lock_dt).total_seconds()
    require(age > lock_max_age,
            f"refusing to break lock: lock age {int(age)}s does not exceed {lock_max_age}s threshold")
    host = meta.get("host")
    pid = meta.get("pid")
    if host == socket.gethostname():
        require(not pid_is_alive(pid),
                f"refusing to break lock: writer process {pid} on host '{host}' is still alive")
    return True


def unlock_state(path, lock_max_age=LOCK_MAX_AGE_SECONDS):
    path = Path(path).resolve()
    lock = path.with_name(path.name + ".lock")
    if not lock.exists():
        return {"ok": True, "unlocked": False, "reason": "no lock file present"}
    _validate_break_lock(lock, lock_max_age)
    lock.unlink()
    return {"ok": True, "unlocked": True}


@contextmanager
def file_lock(path, break_lock=False, lock_max_age=LOCK_MAX_AGE_SECONDS):
    lock = path.with_name(path.name + ".lock")
    if break_lock and lock.exists():
        _validate_break_lock(lock, lock_max_age)
        lock.unlink(missing_ok=True)
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        metadata = {
            "pid": os.getpid(),
            "host": socket.gethostname(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        os.write(descriptor, json.dumps(metadata).encode("utf-8"))
        os.close(descriptor)
        descriptor = None
        yield
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if lock.exists():
            lock.unlink()


def atomic_write(path, state):
    validate(state)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix="." + path.name + ".", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(state, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def _prepare_candidate_for_save(candidate, skip_auto_sha_qids=()):
    prepared = copy.deepcopy(candidate)
    for question in prepared["questions"]:
        if "criteria" in question and "criteria_sha" not in question and question["id"] not in skip_auto_sha_qids:
            question["criteria_sha"] = canonical_criteria_sha(question["criteria"])
    if "validation" in prepared:
        prepared["validation"] = "validated"
    return prepared


def save_state(path, candidate, initialize=False, break_lock=False, lock_max_age=LOCK_MAX_AGE_SECONDS):
    path = Path(path).resolve()
    validate(candidate)
    with file_lock(path, break_lock=break_lock, lock_max_age=lock_max_age):
        if initialize:
            require(not path.exists(), "state already exists; use show or update")
            require(candidate["revision"] == 0, "initial revision must be 0")
            candidate = _prepare_candidate_for_save(candidate)
        else:
            current = read_state(path)
            require(candidate["revision"] == current["revision"], "stale revision; reload state and reapply changes")
            # Existing attempts are historical records; corrections belong in new attempts.
            old = {attempt["id"]: attempt for attempt in current["attempts"]}
            new = {attempt["id"]: attempt for attempt in candidate["attempts"]}
            require(all(new.get(aid) == attempt for aid, attempt in old.items()),
                    "existing attempts cannot be removed or changed; append a new attempt")
            assessed_questions = {attempt["question_id"] for attempt in old.values()}
            old_questions = {q["id"]: q for q in current["questions"]}
            new_questions = {q["id"]: q for q in candidate["questions"]}
            require(all(new_questions.get(qid) == old_questions[qid] for qid in assessed_questions),
                    "questions with attempts cannot change; create a fresh question id")
            cur_pos, new_pos = current["position"], candidate["position"]
            pending_qid = cur_pos.get("question_id")
            pending_assist = cur_pos.get("assistance", "none")
            if pending_qid and pending_assist != "none":
                for aid, attempt in new.items():
                    if aid not in old and attempt["question_id"] == pending_qid and attempt["kind"] != "delayed-retrieval":
                        require(ASSISTANCE_RANK[attempt["assistance"]] >= ASSISTANCE_RANK[pending_assist],
                                f"new attempt on {pending_qid} must preserve pending position.assistance ('{pending_assist}')")
            if pending_qid is not None and new_pos.get("question_id") not in (None, pending_qid):
                if pending_assist != "none" or cur_pos.get("hints"):
                    require(new_pos.get("assistance", "none") == "none" and not new_pos.get("hints"),
                            "reset position.assistance and position.hints when changing question_id")
            candidate = _prepare_candidate_for_save(candidate, skip_auto_sha_qids=assessed_questions)
            candidate["revision"] = current["revision"] + 1
        atomic_write(path, candidate)
    return candidate


def migrate_state(path):
    path = Path(path).resolve()
    with file_lock(path):
        current = read_state(path)
        updated = copy.deepcopy(current)
        changed = False
        if not updated.get("course_id"):
            updated["course_id"] = str(uuid.uuid4())
            changed = True
        cur_min = updated.get("min_helper_version")
        if not cur_min or parse_version(cur_min, "min_helper_version") < parse_version(HELPER_VERSION, "HELPER_VERSION"):
            updated["min_helper_version"] = HELPER_VERSION
            changed = True
        if changed:
            updated["revision"] = current["revision"] + 1
            atomic_write(path, updated)
    return {
        "ok": True,
        "revision": updated["revision"],
        "migrated": changed,
        "course_id": updated["course_id"],
        "min_helper_version": updated["min_helper_version"],
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("init", "show", "validate", "update", "unlock", "migrate", "schedule", "readiness", "repair", "due"):
        child = sub.add_parser(command)
        child.add_argument("path", type=Path)
        if command == "init":
            child.add_argument("--topic", default="")
            child.add_argument("--goal", default="")
        if command == "show":
            child.add_argument("--include-keys", action="store_true", help="include unredacted question criteria, answers, and keys")
        if command == "update":
            child.add_argument("--from", dest="candidate", required=True, type=Path)
            child.add_argument("--auto-schedule", action="store_true", help="compute next_review_date and failed delayed-retrieval status for new attempts")
            child.add_argument("--date", default=None, help="ISO date YYYY-MM-DD used by --auto-schedule")
            child.add_argument("--break-lock", action="store_true", help="remove an expired lock whose local writer PID is dead")
            child.add_argument("--lock-max-age", type=float, default=LOCK_MAX_AGE_SECONDS, help="minimum lock age in seconds before --break-lock is allowed")
        if command == "unlock":
            child.add_argument("--break-lock", action="store_true", help="explicitly break an expired lock whose local writer PID is dead")
            child.add_argument("--lock-max-age", type=float, default=LOCK_MAX_AGE_SECONDS, help="minimum lock age in seconds before unlocking")
        if command == "schedule":
            child.add_argument("--date", default=None, help="ISO date YYYY-MM-DD (defaults to attempt date or today in preferences.timezone/UTC)")
            child.add_argument("--dry-run", action="store_true", help="compute schedule without writing state")
        if command in ("readiness", "repair"):
            child.add_argument("--chapter", required=True)
        if command == "repair":
            child.add_argument("--generate", action="store_true", help="include generic question drafts; does not save them")
        if command == "due":
            child.add_argument("--date", default=None, help="ISO date YYYY-MM-DD (defaults to today in preferences.timezone/UTC)")
    args = parser.parse_args()
    try:
        if args.command == "init":
            warnings = check_init_path(args.path)
            template = SKILL_ROOT / "assets" / "session-state.json"
            state = read_state(template)
            state.update(
                topic=args.topic,
                goal=args.goal,
                course_id=str(uuid.uuid4()),
                min_helper_version=HELPER_VERSION,
            )
            result = save_state(args.path, state, initialize=True)
            output = {
                "ok": True,
                "revision": result["revision"],
                "course_id": result["course_id"],
                "min_helper_version": result["min_helper_version"],
                "warnings": warnings,
            }
        elif args.command == "show":
            output = show_state(read_state(args.path), include_keys=args.include_keys)
        elif args.command == "validate":
            result = read_state(args.path)
            output = {"ok": True, "revision": result["revision"]}
        elif args.command == "update":
            require(args.path.resolve() != args.candidate.resolve(), "candidate must be a separate file")
            if args.auto_schedule:
                candidate = load_json_state(args.candidate)
                current = read_state(args.path)
                old_ids = {att["id"] for att in current["attempts"]}
                new_ids = {att["id"] for att in candidate.get("attempts", []) if isinstance(att, dict) and att.get("id") not in old_ids}
                if new_ids:
                    candidate, _, _ = schedule_state(candidate, target_date=args.date, only_attempt_ids=new_ids)
                else:
                    validate(candidate)
            else:
                candidate = read_state(args.candidate)
            result = save_state(args.path, candidate, break_lock=args.break_lock, lock_max_age=args.lock_max_age)
            output = {
                "ok": True,
                "revision": result["revision"],
                "warnings": scan_attempt_secrets(result),
            }
        elif args.command == "unlock":
            output = unlock_state(args.path, lock_max_age=args.lock_max_age)
        elif args.command == "migrate":
            output = migrate_state(args.path)
        elif args.command == "schedule":
            path = args.path.resolve()
            if args.dry_run:
                current = load_json_state(path)
                updated, scheduled_items, changed = schedule_state(current, target_date=args.date)
                output = {
                    "ok": True,
                    "revision": current["revision"],
                    "changed": changed,
                    "scheduled": scheduled_items,
                }
            else:
                with file_lock(path):
                    current = load_json_state(path)
                    updated, scheduled_items, changed = schedule_state(current, target_date=args.date)
                    if changed:
                        updated["revision"] = current["revision"] + 1
                        atomic_write(path, updated)
                output = {
                    "ok": True,
                    "revision": updated["revision"],
                    "changed": changed,
                    "scheduled": scheduled_items,
                }
        elif args.command == "readiness":
            output = readiness(read_state(args.path), args.chapter)
        elif args.command == "repair":
            output = repair(read_state(args.path), args.chapter, args.generate)
        elif args.command == "due":
            output = due(read_state(args.path), args.date)
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError) as exc:
        print(f"State error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
