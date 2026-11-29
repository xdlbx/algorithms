"""Rank ready research candidates and maintain the queue's Markdown display."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from html import escape
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import quote, urlsplit


POLICY = Path(__file__).resolve().parents[1]
BRIEFS = Path("prioritization/research-queue/briefs.md")
START = "<!-- ranked-queue:start -->"
END = "<!-- ranked-queue:end -->"
STAGES = ("active", "ready", "blocked", "closed")
ID_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*", re.ASCII)


class QueueError(ValueError):
    """Invalid ledger or display, with a message suitable for the command line."""


@dataclass(frozen=True)
class Candidate:
    id: str
    title: str
    category: str
    stage: str
    reach: int
    depth: int
    likelihood: int
    effort: int
    evidence: tuple[str, ...]
    rationale: str
    application: str | None = None

    @property
    def impact(self) -> int:
        return max(self.reach, self.depth)

    @property
    def score(self) -> int:
        return self.impact * self.likelihood


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise QueueError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def valid_url(value: object) -> bool:
    if not isinstance(value, str) or not value or not value.isascii():
        return False
    if any(ord(ch) < 33 or ord(ch) == 127 for ch in value) or "\\" in value:
        return False
    if re.search(r"%(?![0-9a-fA-F]{2})", value):
        return False
    try:
        url = urlsplit(value)
        host = url.hostname
        _ = url.port  # Reject malformed or out-of-range ports.
    except ValueError:
        return False
    if url.scheme not in ("http", "https") or not host or url.username is not None:
        return False
    # IPv6 literals are validated by urlsplit. Require DNS-compatible labels otherwise.
    if ":" in host:
        return True
    label = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    return all(re.fullmatch(label, part) for part in host.rstrip(".").split("."))


def read_ledger(path: Path) -> list[Candidate]:
    document = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    if not isinstance(document, dict) or not isinstance(document.get("candidates"), list):
        raise QueueError("the ledger requires a candidates array")
    version = document.get("schema_version", 1)
    if type(version) is not int or version not in (1, 2):
        raise QueueError("schema_version must be 1 or 2")
    candidates = []
    ids = set()
    for index, row in enumerate(document["candidates"]):
        where = f"candidates[{index}]"
        if not isinstance(row, dict):
            raise QueueError(f"{where} must be an object")
        ident = row.get("id")
        if not isinstance(ident, str) or not ID_PATTERN.fullmatch(ident):
            raise QueueError(f"{where}.id must be a lowercase ASCII slug")
        if ident in ids:
            raise QueueError(f"duplicate candidate ID {ident!r}")
        ids.add(ident)
        text_fields = ("title", "category", "application") if version == 2 else ("title", "category")
        for field in text_fields:
            value = row.get(field)
            if not isinstance(value, str) or not value.strip() or not value.isprintable():
                raise QueueError(f"{ident}.{field} must contain printable, single-line text")
        if not isinstance(row.get("rationale"), str) or not row["rationale"].strip():
            raise QueueError(f"{ident}.rationale must explain the ratings")
        if row.get("stage") not in STAGES:
            raise QueueError(f"{ident}.stage must be one of {', '.join(STAGES)}")
        for field in ("reach", "depth", "likelihood", "effort"):
            rating = row.get(field)
            if type(rating) is not int or not 1 <= rating <= 5:
                raise QueueError(f"{ident}.{field} must be an integer from 1 to 5")
        evidence = row.get("evidence")
        if not isinstance(evidence, list) or not evidence or not all(map(valid_url, evidence)):
            raise QueueError(f"{ident}.evidence must contain absolute HTTP(S) source URLs")
        if len(evidence) != len(set(evidence)):
            raise QueueError(f"{ident}.evidence repeats a URL")
        candidates.append(Candidate(
            id=ident, title=row["title"], category=row["category"], stage=row["stage"],
            reach=row["reach"], depth=row["depth"], likelihood=row["likelihood"],
            effort=row["effort"], evidence=tuple(evidence), rationale=row["rationale"],
            application=row["application"] if version == 2 else None,
        ))
    if sum(candidate.stage == "active" for candidate in candidates) > 1:
        raise QueueError("only one candidate can be active")
    minimum = document.get("minimum_runnable", 0)
    if type(minimum) is not int or minimum < 0:
        raise QueueError("minimum_runnable must be a nonnegative integer")
    runnable = sum(candidate.stage in ("active", "ready") for candidate in candidates)
    if runnable < minimum:
        raise QueueError(f"only {runnable} runnable studies, at least {minimum} required")
    return candidates


def ready_order(candidates: list[Candidate]) -> list[Candidate]:
    ready = (candidate for candidate in candidates if candidate.stage == "ready")
    return sorted(ready, key=lambda c: (-c.score, c.effort, -c.likelihood, c.id))


def next_candidate(candidates: list[Candidate]) -> Candidate | None:
    active = next((c for c in candidates if c.stage == "active"), None)
    if active:
        return active
    ready = ready_order(candidates)
    return ready[0] if ready else None


def markdown_text(value: str) -> str:
    # In a table cell, pipes, formatting, raw HTML and links must stay literal.
    value = escape(value, quote=False)
    return re.sub(r"([\\`*_\[\]|~])", r"\\\1", value)


def source_link(index: int, url: str) -> str:
    # Percent-encode Markdown delimiters while preserving existing URL escapes.
    parts = urlsplit(url)
    safe = ":/@!$&'*+,;=%-._~"
    target = parts._replace(path=quote(parts.path, safe=safe),
                            query=quote(parts.query, safe=safe + "?"),
                            fragment=quote(parts.fragment, safe=safe + "?")).geturl()
    return f"[{index}]({target})"


def legacy_display(candidates: list[Candidate]) -> str:
    """Keep version 1 pages checkable without rewriting their ledger or display."""
    active = next((c for c in candidates if c.stage == "active"), None)
    status = (f"**Active research** — {markdown_text(active.title)} "
              f"(`{active.id}`, score {active.score}).") if active else "No candidate is active."
    lines = [status, ""]
    waiting = ready_order(candidates)
    if waiting:
        lines.extend([
            "| Ready rank | Candidate and sources | Category | Reach | Depth | Impact | Likelihood | Effort | Score |",
            "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ])
        for rank, candidate in enumerate(waiting, 1):
            links = ", ".join(source_link(i, url) for i, url in enumerate(candidate.evidence, 1))
            title = f"{markdown_text(candidate.title)} (`{candidate.id}`) · {links}"
            lines.append(
                f"| {rank} | {title} | {markdown_text(candidate.category)} | {candidate.reach} "
                f"| {candidate.depth} | {candidate.impact} | {candidate.likelihood} "
                f"| {candidate.effort} | {candidate.score} |"
            )
    else:
        lines.append("No candidates are ready.")
    blocked = sum(c.stage == "blocked" for c in candidates)
    closed = sum(c.stage == "closed" for c in candidates)
    lines.extend(["", f"The ledger contains {blocked} blocked and {closed} closed."])
    return "\n".join(lines)


def use_label(c: Candidate, anchors, brief_anchors) -> str:
    label = markdown_text(c.application or c.title)
    if c.id in anchors:
        return f"[{label}](#{c.id})"
    if c.id in brief_anchors:
        return f"[{label}]({BRIEFS.as_posix()}#{c.id})"
    return label


def render(candidates: list[Candidate], detail_anchors=(), brief_anchors=()) -> str:
    if not any(c.application for c in candidates):
        return legacy_display(candidates)
    waiting = ready_order(candidates)
    active = next((c for c in candidates if c.stage == "active"), None)
    rows = [("Active", active)] if active else []
    rows.extend((str(i), c) for i, c in enumerate(waiting, 1))
    lines = []
    if rows:
        lines = ["| Rank | Score | Use and test plan |", "| --- | --- | --- |"]
        for slot, c in rows:
            marker = "**1 · next**" if slot == "1" and not active else slot
            lines.append(f"| {marker} | **{c.score}** ({c.impact}×{c.likelihood})<br>"
                         f"Effort&nbsp;{c.effort} | {use_label(c, detail_anchors, brief_anchors)} |")
        if waiting:
            reason = markdown_text(" ".join(waiting[0].rationale.split()))
            lines.extend(["", f"**Why rank 1?** {reason}"])
        lines.extend(["", "Score multiplies impact by likelihood. Impact is the higher of reach and depth. "
                      "Ties go to lower effort, then higher likelihood, then permanent ID in ASCII order."])
        if active:
            lines.extend(["", "The active experiment keeps its slot. Ranks apply to the ready work behind it."])
        lines.extend([
            "", "<details>", "<summary>Compare all ratings, IDs and primary sources</summary>", "",
            "| Rank | Reach | Depth | Impact | Likelihood | Effort | Score | Candidate and sources |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ])
        for slot, c in rows:
            refs = " · ".join(source_link(i, url) for i, url in enumerate(c.evidence, 1))
            lines.append(f"| {slot} | {c.reach} | {c.depth} | {c.impact} | {c.likelihood} | {c.effort} | "
                         f"{c.score} | `{c.id}` · {markdown_text(c.title)} ({markdown_text(c.category)}) · {refs} |")
        lines.extend(["", "</details>"])
    if not waiting:
        lines.extend(["", "No candidates are ready."] if lines else ["No candidates are ready."])
    archived = sorted((c for c in candidates if c.stage in ("blocked", "closed")),
                      key=lambda c: (c.stage, c.id))
    counts = " · ".join(f"{sum(c.stage == stage for c in candidates)} {stage}" for stage in STAGES)
    lines.extend(["", counts + "."])
    if archived:
        lines.extend(["", "<details>", "<summary>Blocked and closed studies</summary>", ""])
        for c in archived:
            lines.append(f"- **{c.stage.title()}.** {use_label(c, detail_anchors, brief_anchors)}")
        lines.extend(["", "</details>"])
    return "\n".join(lines)


def replace_display(text: str, table: str) -> str:
    lines = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == START]
    ends = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == END]
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise QueueError("the queue page requires exactly one ordered pair of standalone ranked-queue markers")
    first, last = starts[0], ends[0]
    newline = "\r\n" if lines[first].endswith("\r\n") else "\n"
    body = newline + table.replace("\n", newline) + newline * 2
    return "".join(lines[:first + 1]) + body + "".join(lines[last:])


def write_display(path: Path, original: bytes, updated: bytes) -> None:
    # Same-directory rename protects readers from partial writes.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
    try:
        with temporary.open("wb") as output:
            output.write(updated)
        temporary.chmod(path.stat().st_mode & 0o777)
        if path.read_bytes() != original:
            raise QueueError("the queue page changed during rendering; retry with the latest version")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--next", action="store_true", help="print the active candidate or first ready candidate")
    actions.add_argument("--check", action="store_true", help="verify the Markdown display matches the ledger")
    actions.add_argument("--write", action="store_true", help="refresh the Markdown display")
    parser.add_argument("--ledger", type=Path, default=POLICY / "candidates.json")
    parser.add_argument("--page", type=Path, default=POLICY.parents[1] / "RESEARCH_QUEUE.md")
    args = parser.parse_args(argv)
    try:
        candidates = read_ledger(args.ledger)
        if args.next:
            selected = next_candidate(candidates)
            if selected:
                print(f"{selected.stage}\t{selected.id}\t{selected.title}\tscore={selected.score}")
            else:
                print("No active or ready candidates.")
            return 0
        original = args.page.read_bytes()
        page = original.decode("utf-8")
        anchors = r'^<a name="([a-z0-9-]+)"></a>\r?$'
        details = set(re.findall(anchors, page, re.M))
        briefs = args.page.parent / BRIEFS
        brief_anchors = set(re.findall(anchors, briefs.read_text(encoding="utf-8"), re.M)) if briefs.is_file() else ()
        updated = replace_display(page, render(candidates, details, brief_anchors)).encode("utf-8")
        if original == updated:
            print("Queue display is current.")
            return 0
        if args.check:
            print("Queue display is stale. Run rank.py --write.", file=sys.stderr)
            return 1
        write_display(args.page, original, updated)
        print("Updated the queue display.")
        return 0
    except (OSError, ValueError) as error:
        print(f"Queue error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
