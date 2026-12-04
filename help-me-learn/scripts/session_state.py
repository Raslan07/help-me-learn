"""Validate and atomically save explicit, versioned learner-state files."""

import argparse
from contextlib import contextmanager
import copy
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


SKILL_ROOT = Path(__file__).resolve().parents[1]
STATUSES = {"unassessed", "needs-practice", "demonstrated-with-help", "demonstrated-independently"}
PHASES = {"intake", "learning", "assessment", "review", "paused", "complete"}
ASSISTANCE_RANK = {"none": 0, "hint": 1, "solution": 2}
FADING_STEPS = ("worked", "faded", "independent")
BLOOM_LEVELS = ("understand", "apply", "analyze", "evaluate", "create")
REDACTED_VALUE = "[REDACTED]"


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


def validate(state):
    fields(state, ["schema_version", "revision", "topic", "goal", "language", "position",
                   "sources", "chapters", "questions", "attempts", "preferences", "next_action"], "state")
    require(type(state["schema_version"]) is int and state["schema_version"] == 1,
            "unsupported schema_version; preserve the file and migrate explicitly")
    require(type(state["revision"]) is int and state["revision"] >= 0, "revision must be a nonnegative integer")
    for key in ("topic", "goal", "language", "next_action"):
        string(state[key], key)
    require(isinstance(state["preferences"], dict), "preferences must be an object")
    for key, value in state["preferences"].items():
        string(value, f"preferences.{key}")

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
        if latest is not None and latest.get("result") == "fail":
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
    details, required = [], set()
    for outcome in chapters[chapter_id]["outcomes"]:
        direct = outcome.get("prerequisite_outcome_ids", [])
        dependencies = dependency_closure(outcomes, direct)
        required.update(dependencies)
        details.append({"id": outcome["id"], "description": outcome["description"],
                        "prerequisites": direct,
                        "status": {oid: outcomes[oid][1]["status"] for oid in direct},
                        "transitive_prerequisites": [oid for oid in order if oid in dependencies]})
    gaps = []
    for oid in order:
        owner, outcome = outcomes[oid]
        if oid in required and outcome["status"] != "demonstrated-independently":
            gaps.append({"outcome_id": oid, "chapter_id": owner,
                         "description": outcome["description"], "current_status": outcome["status"],
                         "repair_suggestion": f"Try one fresh explanation or application of '{outcome['description']}' from {chapters[owner]['title']}; check it without hints."})
    return {"chapter_id": chapter_id, "chapter_title": chapters[chapter_id]["title"],
            "readiness": "not_ready" if gaps else "ready",
            "details": {"outcomes": details, "gaps": gaps}}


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
    if target_date is None:
        target_dt = datetime.now(timezone.utc).date()
    else:
        target_dt = iso_date(target_date, "date")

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


def show_state(state, include_keys=False):
    if include_keys:
        return state
    redacted = copy.deepcopy(state)
    for question in redacted["questions"]:
        for secret_field in ("criteria", "answer", "key"):
            if secret_field in question:
                question[secret_field] = REDACTED_VALUE
    return redacted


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


def read_state(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        return validate(json.load(stream, object_pairs_hook=unique_object, parse_constant=reject_constant))


@contextmanager
def file_lock(path):
    lock = path.with_name(path.name + ".lock")
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.close(descriptor)
        yield
    finally:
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


def save_state(path, candidate, initialize=False):
    path = Path(path).resolve()
    validate(candidate)
    with file_lock(path):
        if initialize:
            require(not path.exists(), "state already exists; use show or update")
            require(candidate["revision"] == 0, "initial revision must be 0")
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
            candidate = dict(candidate, revision=current["revision"] + 1)
        atomic_write(path, candidate)
    return candidate


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("init", "show", "validate", "update", "readiness", "repair", "due"):
        child = sub.add_parser(command)
        child.add_argument("path", type=Path)
        if command == "init":
            child.add_argument("--topic", default="")
            child.add_argument("--goal", default="")
        if command == "show":
            child.add_argument("--include-keys", action="store_true", help="include unredacted question criteria, answers, and keys")
        if command == "update":
            child.add_argument("--from", dest="candidate", required=True, type=Path)
        if command in ("readiness", "repair"):
            child.add_argument("--chapter", required=True)
        if command == "repair":
            child.add_argument("--generate", action="store_true", help="include generic question drafts; does not save them")
        if command == "due":
            child.add_argument("--date", default=None, help="ISO date YYYY-MM-DD (defaults to today UTC)")
    args = parser.parse_args()
    try:
        if args.command == "init":
            warnings = check_init_path(args.path)
            template = SKILL_ROOT / "assets" / "session-state.json"
            state = read_state(template)
            state.update(topic=args.topic, goal=args.goal)
            result = save_state(args.path, state, initialize=True)
            output = {"ok": True, "revision": result["revision"], "warnings": warnings}
        elif args.command == "show":
            output = show_state(read_state(args.path), include_keys=args.include_keys)
        elif args.command == "validate":
            result = read_state(args.path)
            output = {"ok": True, "revision": result["revision"]}
        elif args.command == "update":
            require(args.path.resolve() != args.candidate.resolve(), "candidate must be a separate file")
            result = save_state(args.path, read_state(args.candidate))
            output = {"ok": True, "revision": result["revision"]}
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
