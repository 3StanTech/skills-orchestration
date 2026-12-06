#!/usr/bin/env python3
"""Golden context packets: five launchable forms (one a design brief), and packets that must be rejected for specific reasons."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
CHECK = HERE.parent / "scripts" / "packet-check.py"
FIX = HERE / "fixtures"


class PacketCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name) / "repo"
        self.work.mkdir()
        for name in ("calc.py", "test_calc.py"):
            (self.work / name).write_text("")
        self.env = dict(os.environ)

    def tearDown(self):
        self.tmp.cleanup()

    def run_fixture(self, name, edit=lambda text: text):
        packet = Path(self.tmp.name) / name
        packet.write_text(edit((FIX / name).read_text().replace("{{WORKDIR}}", str(self.work))))
        return subprocess.run(["python3", str(CHECK), str(packet)], env=self.env, text=True, capture_output=True)

    def test_good_packet_passes(self):
        r = self.run_fixture("packet-good.md")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_a_packet_that_is_not_utf8_fails_with_one_line(self):
        packet = Path(self.tmp.name) / "packet-cp1252.md"
        packet.write_bytes(b"# Context packet\n\n**Goal:** caf\xe9 \x97 a test\n")  # Windows-1252 bytes: e-acute, em dash
        r = subprocess.run(["python3", str(CHECK), str(packet)], env=self.env, text=True, capture_output=True)
        self.assertEqual(r.returncode, 2, r.stderr)
        lines = r.stdout.splitlines()
        self.assertEqual(len(lines), 1, r.stdout)
        self.assertTrue(lines[0].startswith(f"packet\tcannot read {packet}: not UTF-8 (byte "), lines[0])
        self.assertEqual(r.stderr, "")

    def test_annotated_owned_entries_pass(self):
        r = self.run_fixture("packet-annotated.md")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_deleted_owned_files_pass(self):
        r = self.run_fixture("packet-delete.md")  # one marked (delete), one asserted absent by `test ! -e`
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_read_only_review_passes(self):
        r = self.run_fixture("packet-review.md")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_read_only_form_needs_review_task_type(self):
        r = self.run_fixture("packet-review.md", lambda t: t.replace("**Task type:** review", "**Task type:** standard"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("owned file 'none' does not exist", r.stdout)
        self.assertIn("'report: findings list in the Report format' has no runnable", r.stdout)

    def test_thin_packet_lists_every_gap(self):
        r = self.run_fixture("packet-thin.md")
        self.assertEqual(r.returncode, 2)
        for problem in ("goal is empty", "is not an existing absolute path", "owned-file list is empty",
                        "acceptance has no bullets", "network task has no smoke test",
                        "report format is missing STATUS:, FILES:, BLOCKERS:, NOTES:"):
            self.assertIn(problem, r.stdout)

    def test_task_type_must_be_delegable(self):
        for ttype in ("visual", "nonsense"):
            with self.subTest(ttype=ttype):
                r = self.run_fixture("packet-good.md", lambda t: re_type(t, ttype))
                self.assertEqual(r.returncode, 2)
                self.assertIn(f"task type '{ttype}' is not a delegable task type", r.stdout)

    def test_prose_acceptance_is_rejected(self):
        r = self.run_fixture("packet-prose-acceptance.md")
        self.assertEqual(r.returncode, 2)
        self.assertIn("has no runnable `command`", r.stdout)

    def test_placeholder_and_missing_owned_file_are_rejected(self):
        r = self.run_fixture("packet-placeholder.md")
        self.assertEqual(r.returncode, 2)
        self.assertIn("placeholder text left", r.stdout)
        self.assertIn("'missing.py' does not exist", r.stdout)
        self.assertNotIn("docs/USAGE.md", r.stdout)  # marked (new)

    def test_design_brief_passes(self):
        r = self.run_fixture("packet-design-good.md")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_design_brief_without_stop_is_rejected(self):
        r = self.run_fixture("packet-design-no-stop.md")
        self.assertEqual(r.returncode, 2)
        problems = [l for l in r.stdout.splitlines() if l.startswith("packet\t")]
        self.assertEqual(problems, [f"packet\t{EXACT}"])

    def test_design_brief_needs_both_report_sections(self):
        for heading in ("## Decisions for the design lead", "## Open readings"):
            with self.subTest(heading):
                r = self.run_fixture("packet-design-good.md", lambda t, h=heading: t.replace(h, h[3:]))
                self.assertEqual(r.returncode, 2, r.stdout)
                problems = [l for l in r.stdout.splitlines() if l.startswith("packet\t")]
                self.assertEqual(problems, [f"packet\tdesign brief: report format is missing {heading!r}"])

    def test_only_lf_cr_and_crlf_end_a_line(self):
        # U+2028, form feed and vertical tab are text inside a line, never a line end.
        for sep in ("\u2028", "\f", "\v"):
            with self.subTest(sep=repr(sep)):
                r = self.run_fixture("packet-good.md", lambda t, s=sep: t.replace(SMOKE, f"<!-- note -->{s}{KIND}\n\n{SMOKE}"))
                self.assertEqual(r.returncode, 0, r.stdout)
                r = self.run_fixture("packet-design-good.md", lambda t, s=sep: t.replace(LINE, f"{LINE}{s}{s}Do not STOP."))
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn(EXACT, r.stdout)
        r = self.run_fixture("packet-design-good.md", lambda t: t.replace("\n", "\r\n"))
        self.assertEqual(r.returncode, 0, r.stdout)

    # The design-brief contract: the kind line comes first after the title, once.
    def test_design_kind_outside_the_header_is_a_placement_problem(self):
        cases = {
            "a later design line": ("packet-design-good.md", lambda t: t.replace("**Goal:**", f"{KIND}\n\n**Goal:**")),
            "a fenced design line": ("packet-design-good.md", lambda t: t.replace("**Goal:**", f"```text\n{KIND}\n```\n\n**Goal:**")),
            "a second, plain kind": ("packet-design-good.md", lambda t: t.replace("**Goal:**", "**Brief kind:** plain\n\n**Goal:**")),
            "the kind after the goal": ("packet-design-good.md", lambda t: t.replace(f"{KIND}\n", "").replace("**Task type:**", f"{KIND}\n\n**Task type:**", 1)),
            "a plain packet quoting it at column 0": ("packet-good.md", lambda t: t.replace(SMOKE, f"{KIND}\n\n{SMOKE}")),
            "a plain packet quoting it in a fence": ("packet-good.md", lambda t: t.replace(SMOKE, f"~~~~\n{KIND}\n~~~~\n\n{SMOKE}")),
            "a plain packet quoting it in a comment": ("packet-good.md", lambda t: t.replace(SMOKE, f"<!--\n{KIND}\n-->\n\n{SMOKE}")),
        }
        for name, (fixture, edit) in cases.items():
            with self.subTest(name):
                r = self.run_fixture(fixture, edit)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn(PLACEMENT, r.stdout)

    def test_indented_or_other_kinds_leave_a_plain_packet_plain(self):
        cases = {
            "indented quote": lambda t: t.replace(SMOKE, f"    {KIND}\n\n{SMOKE}"),
            "list continuation": lambda t: t.replace(SMOKE, f"- note\n  {KIND}\n\n{SMOKE}"),
            "repeated non-design kinds": lambda t: t.replace(SMOKE, f"**Brief kind:** report\n\n**Brief kind:** plain\n\n{SMOKE}"),
        }
        for name, edit in cases.items():
            with self.subTest(name):
                r = self.run_fixture("packet-good.md", edit)
                self.assertEqual(r.returncode, 0, r.stdout)

    def test_design_kind_without_a_title_line_is_not_a_design_brief(self):
        # No `# ` title: not a design brief (no authority check), and the stray design line is reported.
        r = self.run_fixture("packet-design-no-stop.md", lambda t: t.split("\n", 1)[1])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn(PLACEMENT, r.stdout)
        self.assertNotIn("design authority", r.stdout)

    # The design-brief contract: the authority line is the template sentence, word for word, once.
    def test_exact_authority_sentence_passes(self):
        for name, form in {"trailing spaces": LINE + "  ", "doubled spaces": LINE.replace(" STOP", "  STOP")}.items():
            with self.subTest(name):
                r = self.run_fixture("packet-design-good.md", lambda t, form=form: t.replace(LINE, form))
                self.assertEqual(r.returncode, 0, r.stdout)

    def test_authority_outside_the_contract_fails_by_name(self):
        def swap(value):
            return lambda t: t.replace(LINE, "**Design authority:** " + value)
        cases = {
            "missing": (lambda t: t.replace(LINE + "\n", ""), "design authority field is missing"),
            "a fenced column-0 example too": (lambda t: t.replace("**Goal:**", f"```text\n{LINE}\n```\n\n**Goal:**"), "design authority field is given more than once"),
            "an indented example and a wrong real line": (lambda t: t.replace(LINE, f"    {LINE}\n\n**Design authority:** Choose freely."), EXACT),
            "negated": (swap("Do not under any circumstances STOP and report."), EXACT),
            "emphasised": (lambda t: t.replace("STOP and report", "**STOP** and report"), EXACT),
            "look-alike": (lambda t: t.replace("STOP and report", "ST_OP and re_port"), EXACT),
            "added contradiction": (lambda t: t.replace(LINE, LINE + " Do not STOP. Choose for yourself."), EXACT),
            "contradiction on the next line": (lambda t: t.replace(LINE, LINE + "\nDo not STOP."), EXACT),
            "wrapped": (lambda t: t.replace(" STOP and report", "\nSTOP and report"), EXACT),
            "a conditional rewording": (swap("If a value does not work then STOP and report the options"), EXACT),
        }
        for name, (edit, problem) in cases.items():
            with self.subTest(name):
                r = self.run_fixture("packet-design-good.md", edit)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn(problem, r.stdout)


KIND = "**Brief kind:** design"
SMOKE = "**Smoke test:** none"
SENTENCE = ("Every design value below is decided. If a value does not work or two requirements conflict, "
            "STOP and report the options; do not choose.")
LINE = "**Design authority:** " + SENTENCE
PLACEMENT = "design brief kind must be the first line after the title (and given once)"
EXACT = f'design brief: design authority field must be exactly: "{SENTENCE}"'


def re_type(text, ttype):
    lines = [f"**Task type:** {ttype}" if l.startswith("**Task type:**") else l for l in text.splitlines()]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    unittest.main()
