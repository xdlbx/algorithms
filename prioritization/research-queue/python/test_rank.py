"""Behavioral and CLI tests for the research queue. Uses only the standard library."""

from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
from itertools import permutations, product
import json
from pathlib import Path
import tempfile
import unittest

import rank


def record(ident="base", **changes):
    row = dict(id=ident, title="Count posting-list matches", category="sets", stage="ready",
               reach=2, depth=4, likelihood=3, effort=2,
               evidence=["https://example.org/paper"], rationale="A published workload exercises this operation.")
    return dict(row, **changes)


def candidate(ident="base", **changes):
    return rank.Candidate(**record(ident, **changes))


class RankingTests(unittest.TestCase):
    def test_formula_monotone_across_entire_scale(self):
        for reach, depth, likelihood, effort in product(range(1, 6), repeat=4):
            row = candidate(reach=reach, depth=depth, likelihood=likelihood, effort=effort)
            self.assertEqual(row.score, max(reach, depth) * likelihood)
            for field in ("reach", "depth", "likelihood"):
                value = getattr(row, field)
                if value < 5:
                    raised = replace(row, **{field: value + 1})
                    self.assertGreaterEqual(raised.score, row.score)
                    if field == "likelihood":
                        self.assertGreater(raised.score, row.score)

    def test_niche_can_match_or_outrank_broad_opportunity(self):
        niche = candidate("rare", category="scientific computing", reach=1, depth=5)
        broad = candidate("broad", category="compression", reach=5, depth=1)
        self.assertEqual(niche.score, broad.score)
        self.assertEqual(rank.next_candidate([niche, replace(broad, likelihood=2)]), niche)

    def test_tie_breakers_independent_of_input_order(self):
        candidates = [
            candidate("z", reach=1, depth=2, likelihood=4, effort=4),
            candidate("a", reach=1, depth=2, likelihood=4, effort=4),
            candidate("cheap", reach=1, depth=4, likelihood=2, effort=1),
            candidate("lower-chance", reach=1, depth=4, likelihood=2, effort=4),
            candidate("higher-score", reach=1, depth=3, likelihood=3, effort=5),
        ]
        wanted = ["higher-score", "cheap", "a", "z", "lower-chance"]
        for order in permutations(candidates):
            self.assertEqual([c.id for c in rank.ready_order(list(order))], wanted)

    def test_rerank_after_evidence_change_keeps_active(self):
        first = candidate("first")
        second = candidate("second", depth=1, reach=1)
        self.assertEqual(rank.next_candidate([first, second]), first)
        revised = replace(second, depth=5, likelihood=5)
        self.assertEqual(rank.next_candidate([first, revised]), revised)
        active = replace(first, stage="active")
        self.assertEqual(rank.next_candidate([active, revised]), active)
        self.assertEqual(rank.ready_order([active, revised]), [revised])

    def test_only_ready_competes_and_empty_is_graceful(self):
        closed = candidate("completed", stage="closed", likelihood=5, depth=5)
        blocked = candidate("blocked", stage="blocked", likelihood=5, depth=5)
        ready = candidate("ready", likelihood=1)
        self.assertEqual(rank.next_candidate([closed, ready, blocked]), ready)
        for rows in ([], [closed, blocked]):
            self.assertIsNone(rank.next_candidate(rows))
            self.assertEqual(rank.ready_order(rows), [])
            self.assertIn("No candidates are ready.", rank.render(rows))

    def test_display_escapes_markdown_without_turning_source_into_other_link(self):
        malicious_text = "x | [label](https://bogus.org) <b> _text_ `code`"
        url = "https://example.org/paper/(phase)|raw?one=%7C&two=yes"
        actual = rank.render([candidate(title=malicious_text, category="a|b", evidence=(url,))])
        self.assertIn(r"x \| \[label\]", actual)
        self.assertIn(r"a\|b", actual)
        self.assertIn("&lt;b&gt;", actual)
        self.assertIn(r"\_text\_ \`code\`", actual)
        self.assertIn("(https://example.org/paper/%28phase%29%7Craw?one=%7C&two=yes)", actual)

    def test_old_ledger_display_remains_byte_compatible(self):
        rows = [candidate("ready"), candidate("hold", stage="blocked"), candidate("done", stage="closed")]
        self.assertEqual(rank.render(rows, {"ready"}), """No candidate is active.

| Ready rank | Candidate and sources | Category | Reach | Depth | Impact | Likelihood | Effort | Score |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Count posting-list matches (`ready`) · [1](https://example.org/paper) | sets | 2 | 4 | 4 | 3 | 2 | 12 |

The ledger contains 1 blocked and 1 closed.""")

    def test_valid_ipv6_evidence_link_preserves_host(self):
        url = "https://[2001:db8::1]/one(two)?topic=a|b"
        self.assertTrue(rank.valid_url(url))
        self.assertEqual(rank.source_link(1, url), "[1](https://[2001:db8::1]/one%28two%29?topic=a%7Cb)")

    def test_ready_scores_and_order_are_visible_without_opening_details(self):
        rows = [
            candidate("c", title="Third", depth=4, effort=3, application="Third use."),
            candidate("a", title="First", application="Read <raw> lines | preserve spaces."),
            candidate("b", title="Second", application="Second use."),
        ]
        display = rank.render(rows, {"a", "c"})
        visible, detail = display.split("<details>", 1)
        self.assertTrue(visible.startswith("| Rank | Score | Use and test plan |\n"))
        table = [line for line in visible.splitlines() if line.startswith("|")]
        self.assertEqual(len(table), 5)
        self.assertEqual(table[2:], [
            r"| **1 · next** | **12** (4×3)<br>Effort&nbsp;2 | [Read &lt;raw&gt; lines \| preserve spaces.](#a) |",
            "| 2 | **12** (4×3)<br>Effort&nbsp;2 | Second use. |",
            "| 3 | **12** (4×3)<br>Effort&nbsp;3 | [Third use.](#c) |",
        ])
        self.assertIn("lower effort, then higher likelihood, then permanent ID", visible)
        self.assertIn("Why rank 1?", visible)
        self.assertIn(rows[1].rationale, visible)
        self.assertNotIn("Second use.", detail)
        self.assertNotIn("(#b)", display)
        self.assertIn("| Rank | Reach | Depth | Impact | Likelihood | Effort | Score | Candidate and sources |", detail)
        self.assertIn("| 2 | 2 | 4 | 4 | 3 | 2 | 12 | `b` · Second (sets) · ", detail)
        self.assertIn("| 3 | 2 | 4 | 4 | 3 | 3 | 12 | `c`", detail)
        self.assertEqual(detail.count("https://example.org/paper"), 3)

    def test_active_keeps_slot_and_archived_work_is_outside_ready_table(self):
        rows = [
            candidate("ready", application="Next in line."),
            candidate("active", stage="active", application="Current use."),
            candidate("hold", stage="blocked", application="Blocked use."),
            candidate("done", stage="closed", application="Completed use."),
        ]
        display = rank.render(rows, {"active", "done"})
        visible = display.split("<details>", 1)[0]
        self.assertIn("| Active | **12** (4×3)<br>Effort&nbsp;2 | [Current use.](#active) |", visible)
        self.assertIn("| 1 | **12** (4×3)<br>Effort&nbsp;2 | Next in line. |", visible)
        self.assertNotIn("1 · next", visible)
        self.assertNotIn("Completed use.", visible)
        self.assertIn("- **Closed.** [Completed use.](#done)", display)
        self.assertIn("- **Blocked.** Blocked use.", display)
        no_ready = rank.render(rows[1:], {"active"})
        self.assertIn("No candidates are ready.", no_ready)
        self.assertNotIn("Why rank 1?", no_ready)

    def test_protocol_fragments_land_outside_closed_disclosures(self):
        # GitHub need not auto-expand <details> to reach the linked heading and its example.
        root = rank.POLICY.parents[1]
        pages = [root / "RESEARCH_QUEUE.md", root / rank.BRIEFS]
        anchored = set()
        for page in pages:
            depth = 0
            for line in page.read_text(encoding="utf-8").splitlines():
                if line == "<details>":
                    depth += 1
                elif line == "</details>":
                    depth -= 1
                    self.assertGreaterEqual(depth, 0)
                elif line.startswith('<a name="'):
                    self.assertEqual(depth, 0, line)
                    anchored.add(line.split('"')[1])
            self.assertEqual(depth, 0)
        ready = rank.ready_order(rank.read_ledger(rank.POLICY / "candidates.json"))
        self.assertTrue(all(c.id in anchored for c in ready))

    def test_invalid_or_ambiguous_marker_spans(self):
        for page in ("", rank.START, rank.END, rank.END + "\n" + rank.START,
                     rank.START + "\n" + rank.START + "\n" + rank.END,
                     rank.START + "\n" + rank.END + "\n" + rank.END,
                     "intro " + rank.START + "\n" + rank.END):
            with self.subTest(page=page), self.assertRaises(rank.QueueError):
                rank.replace_display(page, "text")


class LedgerAndCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ledger = Path(self.temp.name) / "candidates.json"
        self.page = Path(self.temp.name) / "queue.md"

    def store(self, *rows):
        self.ledger.write_text(json.dumps({"candidates": rows}), encoding="utf-8")

    def cli(self, action):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            result = rank.main([action, "--ledger", str(self.ledger), "--page", str(self.page)])
        return result, out.getvalue(), err.getvalue()

    def test_extra_metadata_is_accepted_and_ledger_is_read_only(self):
        self.store(record(owner="maintainer", reviewed_on="2026-11-28", stage="active"))
        stored = self.ledger.read_bytes()
        code, out, _ = self.cli("--next")
        self.assertEqual((code, out), (0, "active\tbase\tCount posting-list matches\tscore=12\n"))
        self.assertEqual(self.ledger.read_bytes(), stored)
        self.assertFalse(self.page.exists())

    def test_active_collision_and_duplicate_ids_are_errors(self):
        for rows in ([record("a", stage="active"), record("b", stage="active")],
                     [record("a"), record("a", stage="closed")]):
            with self.subTest(rows=rows):
                self.store(*rows)
                self.assertEqual(self.cli("--next")[0], 2)

    def test_malformed_fields_fail_even_on_closed_rows(self):
        bad = {"id": ["", "Us", "u--s", "rôle", " x", 3],
               "title": [None, "  ", "split\nrow"], "rationale": [None, ""],
               "category": [False, "extra\tcolumn"], "stage": [None, "pending", []],
               "reach": [True, 0, 6], "depth": [2.0, "2"], "likelihood": [None, 9], "effort": [-1, 2.5],
               "evidence": [[], False, [42], ["file:///tmp/test"], ["javascript:alert(1)"],
                            ["https://"], ["https://-bad.example"], ["https://user@host.example"],
                            ["https://example.org:65536"], ["https://example.org/%X0"],
                            ["https://example.org/a b"], ["https://example.org", "https://example.org"]]}
        for field, values in bad.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.store(dict(record(stage="closed"), **{field: value}))
                    self.assertEqual(self.cli("--next")[0], 2)

    def test_missing_fields_duplicate_keys_and_invalid_json_shapes(self):
        for field in record():
            incomplete = record()
            del incomplete[field]
            self.store(incomplete)
            with self.subTest(field=field):
                self.assertEqual(self.cli("--next")[0], 2)
        for invalid in ('[]', '{}', '{"candidates": "a"}', '{"candidates": 4, "candidates":[]}',
                        '{"candidates":[false]}', '{"candidates": []', 'null'):
            self.ledger.write_text(invalid, encoding="utf-8")
            with self.subTest(invalid=invalid):
                self.assertEqual(self.cli("--next")[0], 2)

    def test_check_write_recheck_and_keep_outside_bytes(self):
        self.store(record(), record("done", stage="closed"), record("hold", stage="blocked"))
        for nl in ("\n", "\r\n"):
            with self.subTest(newline=repr(nl)):
                head = f"Author’s preface.{nl}{rank.START}{nl}".encode()
                tail = f"{rank.END}{nl}Author’s hand-edited history.".encode()
                self.page.write_bytes(head + tail)
                self.assertEqual(self.cli("--check")[0], 1)
                self.assertEqual(self.page.read_bytes(), head + tail)
                self.assertEqual(self.cli("--write")[0], 0)
                actual = self.page.read_bytes()
                self.assertTrue(actual.startswith(head) and actual.endswith(tail))
                self.assertIn(b"1 blocked and 1 closed.", actual)
                self.assertEqual(self.cli("--check")[0], 0)
                old_stat = self.page.stat()
                self.assertEqual(self.cli("--write")[0], 0)
                self.assertEqual(self.page.stat().st_mtime_ns, old_stat.st_mtime_ns)
                self.assertEqual(self.page.read_bytes(), actual)
                self.store(record(title="A changed title"), record("done", stage="closed"), record("hold", stage="blocked"))
                self.assertEqual(self.cli("--check")[0], 1)
                self.store(record(), record("done", stage="closed"), record("hold", stage="blocked"))

    def test_contended_page_update_preserves_newer_copy(self):
        self.page.write_bytes(b"outside edit")
        with self.assertRaises(rank.QueueError):
            rank.write_display(self.page, b"outdated content", b"derived content")
        self.assertEqual(self.page.read_bytes(), b"outside edit")

    def test_version_two_requires_an_application_and_old_ledgers_still_rank(self):
        for stage in rank.STAGES:
            row = record(stage=stage)
            for value in (None, "", "  ", "two\nlines", 1):
                with self.subTest(stage=stage, value=value):
                    data = dict(row) if value is None else dict(row, application=value)
                    self.ledger.write_text(json.dumps({"schema_version": 2, "candidates": [data]}))
                    self.assertEqual(self.cli("--next")[0], 2)
        for version in (0, 3, True, "2", 2.0):
            self.ledger.write_text(json.dumps({"schema_version": version, "candidates": []}))
            self.assertEqual(self.cli("--next")[0], 2)
        # An unversioned ledger may already use this name for unrelated extra metadata.
        self.store(record(application={"project": 7}))
        self.assertEqual(self.cli("--next")[0], 0)
        self.assertNotIn("<details>", rank.render(rank.read_ledger(self.ledger)))

    def test_version_two_links_to_existing_details_and_preserves_crlf(self):
        ledger = {"schema_version": 2, "candidates": [record(application="A reader needs a count.")]}
        self.ledger.write_text(json.dumps(ledger))
        self.page.write_bytes((rank.START + "\r\n" + rank.END + '\r\n<a name="base"></a>\r\n').encode())
        self.assertEqual(self.cli("--write")[0], 0)
        self.assertIn(b"[A reader needs a count.](#base)", self.page.read_bytes())
        self.assertEqual(self.cli("--check")[0], 0)

    def test_runnable_floor_counts_active_and_ready_but_excludes_archived_studies(self):
        ledger = {
            "minimum_runnable": 2,
            "candidates": [
                record("working", stage="active"),
                record("next", stage="ready"),
                record("done", stage="closed"),
                record("waiting", stage="blocked"),
            ],
        }
        self.ledger.write_text(json.dumps(ledger))
        self.assertEqual(self.cli("--next")[0], 0)
        ledger["candidates"][1]["stage"] = "closed"
        self.ledger.write_text(json.dumps(ledger))
        code, _, diagnostic = self.cli("--next")
        self.assertEqual(code, 2)
        self.assertIn("only 1 runnable studies, at least 2 required", diagnostic)

    def test_links_to_briefs_in_the_catalog(self):
        ledger = {"schema_version": 2, "candidates": [record(application="Count events.")]}
        self.ledger.write_text(json.dumps(ledger))
        self.page.write_text(rank.START + "\n" + rank.END + "\n")
        briefs = self.page.parent / rank.BRIEFS
        briefs.parent.mkdir(parents=True)
        briefs.write_text('<a name="base"></a>\n')
        self.assertEqual(self.cli("--write")[0], 0)
        self.assertIn(f"[Count events.]({rank.BRIEFS.as_posix()}#base)", self.page.read_text())

    def test_no_items_and_unwritable_display_inputs(self):
        self.store()
        self.assertEqual(self.cli("--next")[:2], (0, "No active or ready candidates.\n"))
        self.assertEqual(self.cli("--check")[0], 2)
        self.page.write_bytes(b"human notes only")
        self.assertEqual(self.cli("--write")[0], 2)
        self.assertEqual(self.page.read_bytes(), b"human notes only")


if __name__ == "__main__":
    unittest.main()
