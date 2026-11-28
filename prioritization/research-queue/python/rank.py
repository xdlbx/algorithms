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


def candidate_label(candidate: Candidate, detail_anchors) -> str:
    title = markdown_text(candidate.title)
    return f"[{title}](#{candidate.id})" if candidate.id in detail_anchors else title


def render(candidates: list[Candidate], detail_anchors=()) -> str:
    waiting = ready_order(candidates)
    active = next((c for c in candidates if c.stage == "active"), None)
    if active:
        label = candidate_label(active, detail_anchors) if active.application else markdown_text(active.title)
        status = (f"**Active research** — {label} "
                  f"(`{active.id}`, score {active.score}).")
    else:
        status = "No candidate is active."
    lines = [status, ""]
    if active and active.application:
        lines.extend([markdown_text(active.application), ""])
    if waiting:
        show_applications = any(candidate.application for candidate in waiting)
        if show_applications:
            for rank, candidate in enumerate(waiting, 1):
                label = candidate_label(candidate, detail_anchors)
                description = markdown_text(candidate.application or "")
                lines.append(f"{rank}. **{label}.** {description}".rstrip())
            lines.extend(["", "<details>", "<summary>Priority scores and primary sources</summary>", ""])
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
        if show_applications:
            lines.extend(["", "</details>"])
    else:
        lines.append("No candidates are ready.")
    blocked = sum(c.stage == "blocked" for c in candidates)
    closed = sum(c.stage == "closed" for c in candidates)
    lines.extend(["", f"The ledger contains {blocked} blocked and {closed} closed."])
    archived = sorted((c for c in candidates if c.stage in ("closed", "blocked") and c.application),
                      key=lambda c: (c.stage, c.id))
    if archived:
        lines.extend(["", "<details>", "<summary>Applications for closed or blocked studies</summary>", ""])
        for candidate in archived:
            lines.append(f"- **{candidate_label(candidate, detail_anchors)}** ({candidate.stage}). "
                         + markdown_text(candidate.application))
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
        anchors = set(re.findall(r'^<a name="([a-z0-9-]+)"></a>\r?$', page, re.M))
        updated = replace_display(page, render(candidates, anchors)).encode("utf-8")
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
