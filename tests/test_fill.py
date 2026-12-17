"""The Action draws a wall, not a bordered table."""

from __future__ import annotations

import json
import re
import importlib.util
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
FILL = ROOT / "fill.py"


def _load():
    spec = importlib.util.spec_from_file_location("readme_contributors_fill", FILL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FillTest(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = _load()

    def test_action_manifest_is_composite(self) -> None:
        text = (ROOT / "action.yml").read_text(encoding="utf-8")
        self.assertIn("using: composite", text)
        self.assertIn("fill.py", text)

    def test_readme_has_a_live_demo(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("<!-- demo: live -start -->", text)
        self.assertIn('href="https://github.com/YauhenBichel"', text)
        self.assertIn(".github/faces/YauhenBichel.svg", text)
        self.assertTrue((ROOT / "docs" / "demo.svg").is_file())
        self.assertIn("<svg", (ROOT / "docs" / "demo.svg").read_text(encoding="utf-8"))
        self.assertIn("layout: tiles", text)
        self.assertIn("theme: midnight", text)
        self.assertIn("GitHub Action", text)
        self.assertIn("yauhenbichel.github.io/readme-contributors", text)
        self.assertIn("## What", text)
        self.assertIn("## Why", text)
        self.assertIn("## How", text)
        self.assertIn("### Keep credits low", text)
        self.assertIn("readme-contributors-ai-demo.gif", text)
        self.assertIn("The wall is still the people the contributors API lists", text)
        self.assertIn("Zero-config leaves the wall with no caption", text)
        self.assertIn("Filled from the GitHub contributors API", text)
        self.assertIn("Stale files are removed when a login leaves the wall", text)
        self.assertIn("| `overlap` | `0.64` |", text)
        self.assertIn("## Examples", text)
        self.assertIn("## Used by", text)
        self.assertIn("YauhenBichel/py-harness", text)
        self.assertIn("MoleCare/molecare-mcp", text)
        self.assertIn("#demo", text)
        self.assertIn("./docs/media/readme-contributors-demo.gif", text)
        self.assertTrue((ROOT / "docs" / "media" / "readme-contributors-demo.gif").is_file())
        self.assertIn("YauhenBichel/merge-cheer", text)
        self.assertIn("github.com/search?q=YauhenBichel%2Freadme-contributors", text)
        for name in (
            "layout-stickers.svg",
            "layout-grid.svg",
            "layout-tiles.svg",
            "layout-list.svg",
            "layout-compact.svg",
            "layout-wave.svg",
            "layout-orbit.svg",
            "layout-honeycomb.svg",
            "layout-ribbon.svg",
            "layout-constellation.svg",
            "layout-banner.svg",
            "theme-midnight.svg",
            "theme-sunrise.svg",
            "theme-forest.svg",
            "theme-ocean.svg",
            "theme-mono.svg",
        ):
            path = ROOT / "docs" / name
            self.assertTrue(path.is_file(), name)
            self.assertIn("<svg", path.read_text(encoding="utf-8"))
        self.assertIn("Contributor and closed-PR lists are paged up to that cap", text)

    def test_svg_facepile_clips_to_a_circle(self) -> None:
        svg = self.mod.render_svg(
            [
                {"login": "alice", "name": "Alice Example"},
                {"login": "bob", "name": "Bob"},
            ],
            {"alice": self.mod.TINY_PNG},
        )
        self.assertIn('clip-path="url(#c0)"', svg)
        self.assertIn("data:image/png;base64,", svg)
        self.assertIn("hsl(", svg)
        self.assertNotIn("<table>", svg)

    def test_ninth_person_wraps_to_a_second_row(self) -> None:
        people = [{"login": f"u{i}", "name": f"User {i}"} for i in range(9)]
        svg = self.mod.render_svg(people, size=72, columns=8)
        self.assertIn('height="166"', svg)

    def test_default_overlap_matches_the_old_facepile_step(self) -> None:
        people = [{"login": f"u{i}", "name": f"U{i}"} for i in range(3)]
        default = self.mod.svg_width(people, 72, 8, layout="facepile")
        explicit = self.mod.svg_width(
            people, 72, 8, layout="facepile", overlap=0.64
        )
        self.assertEqual(default, explicit)
        self.assertEqual(default, 4 * 2 + 72 + int(72 * 0.64) * 2)

    def test_overlap_one_grows_width_linearly(self) -> None:
        three = [{"login": f"u{i}", "name": f"U{i}"} for i in range(3)]
        four = [{"login": f"u{i}", "name": f"U{i}"} for i in range(4)]
        wide3 = self.mod.svg_width(three, 72, 8, layout="facepile", overlap=1)
        wide4 = self.mod.svg_width(four, 72, 8, layout="facepile", overlap=1)
        self.assertEqual(wide4 - wide3, 72)
        svg = self.mod.render_svg(four, layout="facepile", size=72, overlap=1)
        self.assertNotIn("<table>", svg)

    def test_grid_does_not_overlap_faces(self) -> None:
        people = [{"login": "alice", "name": "Alice"}, {"login": "bob", "name": "Bob"}]
        svg = self.mod.render_svg(people, layout="grid", size=72, columns=8)
        self.assertIn('cx="44.0"', svg)
        self.assertIn('cx="128.0"', svg)
        self.assertNotIn("<table>", svg)

    def test_tiles_use_rounded_rects(self) -> None:
        svg = self.mod.render_svg(
            [{"login": "alice", "name": "Alice"}],
            layout="tiles",
        )
        self.assertIn("<rect", svg)
        self.assertIn('rx="', svg)

    def test_list_writes_the_name_beside_the_face(self) -> None:
        svg = self.mod.render_svg(
            [{"login": "alice", "name": "Alice Example"}],
            layout="list",
        )
        self.assertIn("Alice Example", svg)
        self.assertIn("@alice", svg)

    def test_compact_is_tighter_than_grid(self) -> None:
        people = [{"login": f"u{i}", "name": f"User {i}"} for i in range(4)]
        grid = self.mod.svg_width(people, 72, 8, layout="grid")
        compact = self.mod.svg_width(people, 72, 8, layout="compact")
        self.assertLess(compact, grid)

    def test_midnight_theme_paints_a_dark_frame(self) -> None:
        svg = self.mod.render_svg(
            [{"login": "alice", "name": "Alice"}],
            theme="midnight",
        )
        self.assertIn("#0d1117", svg)
        self.assertIn("#e6edf3", svg)

    def test_wave_lifts_every_other_face(self) -> None:
        people = [{"login": f"u{i}", "name": f"User {i}"} for i in range(4)]
        svg = self.mod.render_svg(people, layout="wave", size=64, columns=8)
        self.assertIn('cy="', svg)
        first = svg.split('cy="', 1)[1].split('"', 1)[0]
        second = svg.split('cy="', 2)[2].split('"', 1)[0]
        self.assertNotEqual(first, second)

    def test_orbit_puts_one_person_in_the_middle(self) -> None:
        people = [{"login": f"u{i}", "name": f"User {i}"} for i in range(5)]
        svg = self.mod.render_svg(people, layout="orbit", size=48)
        self.assertIn('class="link"', svg)
        self.assertIn('r="26.5"', svg)
        self.assertIn('r="24.0"', svg)

    def test_honeycomb_clips_to_a_hex(self) -> None:
        svg = self.mod.render_svg(
            [{"login": "alice", "name": "Alice"}],
            layout="honeycomb",
        )
        self.assertIn("<polygon", svg)

    def test_ribbon_staggers_the_row(self) -> None:
        people = [{"login": "a", "name": "A"}, {"login": "b", "name": "B"}]
        svg = self.mod.render_svg(people, layout="ribbon", size=50)
        self.assertIn('cy="33.0"', svg)
        self.assertIn('cy="51.0"', svg)

    def test_constellation_draws_links(self) -> None:
        people = [{"login": f"u{i}", "name": f"User {i}"} for i in range(3)]
        svg = self.mod.render_svg(people, layout="constellation")
        self.assertIn("<line", svg)
        self.assertIn('class="link"', svg)

    def test_banner_enlarges_the_first_person(self) -> None:
        people = [{"login": "a", "name": "A"}, {"login": "b", "name": "B"}]
        svg = self.mod.render_svg(people, layout="banner", size=40)
        self.assertIn('r="31.0"', svg)
        self.assertIn('r="20.0"', svg)

    def test_stickers_tilt_the_faces(self) -> None:
        people = [{"login": "alice", "name": "Alice"}, {"login": "bob", "name": "Bob"}]
        svg = self.mod.render_svg(people, layout="stickers", size=64)
        self.assertIn('filter="url(#lift)"', svg)
        self.assertIn("rotate(-9", svg)
        self.assertIn("rotate(7", svg)
        self.assertIn("hsl(", svg)

    def test_polaroid_has_a_name_on_the_card(self) -> None:
        svg = self.mod.render_sticker_svg(
            {"login": "alice", "name": "Alice Example"},
            self.mod.TINY_PNG,
            tilt=-9,
        )
        self.assertIn("Alice Example", svg)
        self.assertIn("rotate(-9", svg)
        self.assertIn("#fffdf8", svg)
        self.assertIn("data:image/png;base64,", svg)

    def test_long_sticker_name_is_shortened(self) -> None:
        svg = self.mod.render_sticker_svg(
            {"login": "alice", "name": "A Very Long Display Name"}
        )
        self.assertIn(">A Very Long…</text>", svg)

    def test_unknown_layout_is_a_refusal(self) -> None:
        with self.assertRaises(SystemExit) as raised:
            self.mod.parse_layout("carousel")
        self.assertIn("facepile", str(raised.exception))

    def test_unknown_theme_is_a_refusal(self) -> None:
        with self.assertRaises(SystemExit) as raised:
            self.mod.parse_theme("neon")
        self.assertIn("midnight", str(raised.exception))

    def test_action_manifest_exposes_layout_and_theme(self) -> None:
        text = (ROOT / "action.yml").read_text(encoding="utf-8")
        self.assertIn("layout:", text)
        self.assertIn("theme:", text)
        self.assertIn("LAYOUT:", text)
        self.assertIn("THEME:", text)
        self.assertIn("FACES_PATH:", text)
        self.assertIn("overlap:", text)
        self.assertIn("OVERLAP:", text)
        self.assertIn("default: \"0.64\"", text)

    def test_html_mode_has_no_table(self) -> None:
        html = self.mod.render_wall(
            [{"login": "carol", "name": "Carol"}],
            format="html",
        )
        self.assertIn("github.com/carol", html)
        self.assertNotIn("<table>", html)

    def test_auto_layout_grows_with_the_list(self) -> None:
        self.assertEqual(self.mod.fit_layout("auto", 6), "facepile")
        self.assertEqual(self.mod.fit_layout("auto", 20), "grid")
        self.assertEqual(self.mod.fit_layout("auto", 50), "compact")
        self.assertEqual(self.mod.fit_layout("auto", 100), "compact")
        self.assertEqual(self.mod.fit_layout("orbit", 100), "orbit")

    def test_readme_faces_shrink_for_long_lists(self) -> None:
        self.assertEqual(self.mod.fit_readme_size(8, 72), 72)
        self.assertEqual(self.mod.fit_readme_size(20, 72), 72)
        self.assertEqual(self.mod.fit_readme_size(50, 72), 48)
        self.assertEqual(self.mod.fit_readme_size(100, 72), 36)

    def test_long_readme_wall_credits_every_name(self) -> None:
        people = [{"login": f"user{i}", "name": f"User {i}"} for i in range(20)]
        html = self.mod.render_wall(people)
        for person in people:
            self.assertIn(f'href="https://github.com/{person["login"]}"', html)
        self.assertIn("<span> · </span>", html)
        self.assertNotIn("<table>", html)

    def test_fifty_and_one_hundred_people_all_get_a_link(self) -> None:
        for count in (50, 100):
            people = [{"login": f"u{i}", "name": f"N{i}"} for i in range(count)]
            html = self.mod.render_wall(people)
            with self.subTest(count=count):
                self.assertEqual(
                    html.count('href="https://github.com/'), count * 2
                )


    def test_every_svg_face_links_to_the_profile(self) -> None:
        people = [
            {"login": "alice", "name": "Alice Example"},
            {"login": "bob", "name": "Bob"},
        ]
        svg = self.mod.render_svg(people, {"alice": self.mod.TINY_PNG})
        self.assertIn('<a href="https://github.com/alice" target="_top">', svg)
        self.assertIn('<a href="https://github.com/bob" target="_top">', svg)
        alice = svg.split('<a href="https://github.com/alice"', 1)[1].split(
            "</a>", 1
        )[0]
        self.assertIn("clip-path", alice)
        bob = svg.split('<a href="https://github.com/bob"', 1)[1].split("</a>", 1)[0]
        self.assertIn("hsl(", bob)

    def test_readme_icons_are_profile_links(self) -> None:
        people = [
            {"login": "alice", "name": "Alice"},
            {"login": "bob", "name": "Bob"},
        ]
        html = self.mod.render_wall(
            people,
            svg_href=".github/contributors.svg",
            svg_width=200,
            format="svg",
        )
        self.assertIn(
            '<a href="https://github.com/alice" title="Alice" aria-label="Alice">',
            html,
        )
        self.assertIn(
            'src="https://avatars.githubusercontent.com/alice?s=174"', html
        )
        self.assertIn(
            '<a href="https://github.com/bob" title="Bob" aria-label="Bob">',
            html,
        )
        self.assertIn('width="87"', html)
        self.assertIn('width="66"', html)
        self.assertEqual(html.count('<a href="https://github.com/'), 2)
        self.assertNotIn("contributors.svg", html)
        self.assertNotIn("<table>", html)
        self.assertNotIn("<br", html)

    def test_readme_icons_can_use_polaroid_files(self) -> None:
        html = self.mod.render_wall(
            [{"login": "alice", "name": "Alice"}],
            faces_href=".github/faces",
        )
        self.assertIn('src=".github/faces/alice.svg"', html)
        self.assertIn('href="https://github.com/alice"', html)

    def test_write_faces_deletes_orphan_svgs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "ghost.svg").write_text("<svg></svg>", encoding="utf-8")
            (directory / "notes.txt").write_text("keep", encoding="utf-8")
            nested = directory / "nested"
            nested.mkdir()
            nested_svg = nested / "old.svg"
            nested_svg.write_text("<svg></svg>", encoding="utf-8")
            self.mod.write_faces(directory, [{"login": "alice", "name": "Alice"}])
            self.assertTrue((directory / "alice.svg").is_file())
            self.assertFalse((directory / "ghost.svg").exists())
            self.assertTrue((directory / "notes.txt").is_file())
            self.assertTrue(nested_svg.is_file())

    def test_empty_wall_clears_face_svgs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "ghost.svg").write_text("<svg></svg>", encoding="utf-8")
            self.mod.write_faces(directory, [])
            self.assertEqual(list(directory.glob("*.svg")), [])

    def test_faces_current_is_false_when_an_orphan_remains(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            people = [{"login": "alice", "name": "Alice"}]
            self.mod.write_faces(directory, people)
            (directory / "ghost.svg").write_text("<svg></svg>", encoding="utf-8")
            self.assertFalse(self.mod.faces_current(directory, people))
            self.mod.prune_faces(directory, people)
            self.assertTrue(self.mod.faces_current(directory, people))

    def test_contributors_workflow_pushes_straight_to_main(self) -> None:
        # The wall lands on main with no separate pull request. It used to open
        # one and auto-merge it, which needed Actions to be allowed to create
        # pull requests and left a bot PR in the history for every refresh.
        text = (ROOT / ".github" / "workflows" / "contributors.yml").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("gh pr create", text)
        self.assertNotIn("gh pr merge", text)
        self.assertNotIn("pull-requests: write", text)
        self.assertIn("ssh-key: ${{ secrets.CONTRIBUTORS_DEPLOY_KEY }}", text)
        self.assertIn("git push origin HEAD:main", text)
        # A deploy-key push starts workflows; the refresh must not re-run CI.
        self.assertIn("[skip ci]", text)
        self.assertIn("format: html", text)
        self.assertIn("caption: auto", text)
        self.assertIn("secrets.OPENAI_API_KEY", text)
        self.assertIn(".github/faces", text)

    def test_example_workflow_calls_the_reusable_wall(self) -> None:
        text = (ROOT / "examples" / "contributors.yml").read_text(encoding="utf-8")
        self.assertIn("uses: YauhenBichel/readme-contributors/.github/workflows/wall.yml@v1", text)
        self.assertIn("secrets: inherit", text)
        self.assertIn("branches: [main]", text)
        self.assertNotIn("gh pr create", text)
        # A pull_request trigger is how a wall goes stale: see wall.yml.
        self.assertIsNone(re.search(r"^\s*pull_request(_target)?:", text, re.M))

    def test_reusable_wall_asks_for_no_permissions_of_its_own(self) -> None:
        # A called workflow may not ask for more than its caller grants. When
        # wall.yml asked for pull-requests: read, every caller granting only
        # contents: write failed at startup on every run, before any job ran.
        # The job takes the caller's token instead.
        text = (ROOT / ".github" / "workflows" / "wall.yml").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^permissions:", text, re.M))
        self.assertIsNone(re.search(r"^    permissions:", text, re.M))

    def test_reusable_wall_writes_to_the_default_branch_only(self) -> None:
        text = (ROOT / ".github" / "workflows" / "wall.yml").read_text(encoding="utf-8")
        # Asked of the API: a scheduled run's payload has no repository, so
        # github.event.repository.default_branch is empty on every cron run.
        self.assertIn('/repos/{os.environ[\'GITHUB_REPOSITORY\']}', text)
        self.assertIn('json.load(resp)["default_branch"]', text)
        # Self-hosted runner images may lack the gh CLI; the job must not need it.
        commands = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
        self.assertNotIn("gh api", commands)
        # The runner is the caller's choice, hosted by default.
        self.assertIn("runs-on: ${{ inputs.runs-on }}", text)
        self.assertIn("default: ubuntu-latest", text)
        self.assertNotIn("github.event.repository.default_branch", text)
        self.assertIn('git push origin "HEAD:$BRANCH"', text)
        # A wall drawn on a pull request branch lands stale; never draw it there.
        self.assertIn("github.event_name != 'pull_request'", text)
        self.assertIn("github.event_name != 'pull_request_target'", text)
        # Protected branches push through an optional deploy key.
        self.assertIn("CONTRIBUTORS_DEPLOY_KEY:", text)
        self.assertIn("ssh-key: ${{ secrets.CONTRIBUTORS_DEPLOY_KEY }}", text)
        # Skip-ci only when the deploy key pushed; a token push starts nothing.
        self.assertIn('if [ "$WITH_DEPLOY_KEY" = "true" ]; then', text)
        # Inherited secrets stop at the organisation boundary; a caller elsewhere
        # must be told to pass the key by name, or it will never arrive.
        self.assertIn("secrets: inherit does not cross organisations", text)
        # A ${{ secrets.X }} inside a run: block is substituted before the shell
        # runs, pasting the secret into the script. Only env: may carry one.
        for block in re.findall(r"run: \|\n((?:\s{10,}.*\n?)+)", text):
            self.assertNotIn("${{ secrets.", block)
        # main can move while it runs.
        self.assertIn("git pull --rebase", text)
        self.assertNotIn("gh pr create", text)
        # The markers can live elsewhere: an organisation profile keeps them in
        # profile/README.md. Whatever the action fills is what gets committed.
        self.assertIn("readme: ${{ inputs.readme }}", text)
        self.assertIn('for candidate in "$README_PATH"', text)
        # The sixteen-empty-walls bug must not come back. The header comment
        # quotes the bad line as history, so only commands are checked.
        commands = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
        self.assertNotIn("README readme.md", commands)

    def test_reusable_wall_runs_an_action_that_skips_private_pr_403(self) -> None:
        # v1.9.1's wall.yml still called v1.7.0, which crashed on HTTP 403
        # when a private repository listed merged pull-request authors.
        # CI checkouts are shallow, so this checks the pin against known-bad
        # SHAs and the fill.py in this tree, not `git show <pin>:fill.py`.
        text = (ROOT / ".github" / "workflows" / "wall.yml").read_text(encoding="utf-8")
        self.assertIn("pull-requests: read", text)
        match = re.search(
            r"^      - uses: YauhenBichel/readme-contributors@([0-9a-f]{40})",
            text,
            re.M,
        )
        self.assertIsNotNone(match)
        sha = match.group(1)
        self.assertNotIn(
            sha,
            {
                "06d127a2e5ea32a9d8d6c4a00944d14cf6ea239e",  # v1.7.0
                "6102d1fa62437f9f04020fe53627d503ac3dd26e",  # v1.9.1 still called v1.7.0
            },
        )
        fill = (ROOT / "fill.py").read_text(encoding="utf-8")
        self.assertIn("cannot list pull requests of", fill)
        self.assertIn("`pull-requests: read`", fill)

    def test_display_names_are_escaped(self) -> None:
        nasty = [{"login": "eve", "name": "<script>alert(1)</script>"}]
        html = self.mod.render_wall(nasty, format="html")
        svg = self.mod.render_svg(nasty)
        self.assertNotIn("<script>", html)
        self.assertNotIn("<script>", svg)
        self.assertIn("&lt;script&gt;", html)

    def test_apply_readme_replaces_only_the_marked_block(self) -> None:
        start = self.mod.DEFAULT_START
        end = self.mod.DEFAULT_END
        text = f"before\n{start}\nold\n{end}\nafter\n"
        out = self.mod.apply_readme(text, "new\n")
        self.assertEqual(out, f"before\n{start}\nnew\n{end}\nafter\n")

    def test_apply_readme_skips_markers_inside_a_code_fence(self) -> None:
        start = self.mod.DEFAULT_START
        end = self.mod.DEFAULT_END
        text = (
            "## How\n"
            "\n"
            "```markdown\n"
            f"{start}\n"
            f"{end}\n"
            "```\n"
            "\n"
            "## Contributors\n"
            f"{start}\n"
            "old\n"
            f"{end}\n"
        )
        out = self.mod.apply_readme(text, "new\n")
        self.assertIn("```markdown\n" + start + "\n" + end + "\n```", out)
        self.assertIn(f"{start}\nnew\n{end}", out)
        self.assertNotIn("old", out)

    def test_apply_readme_missing_markers_exits_with_example(self) -> None:
        start = self.mod.DEFAULT_START
        end = self.mod.DEFAULT_END
        for bad_text in ["# Just title\n", f"# Only start\n{start}\n", f"# Only end\n{end}\n"]:
            with self.subTest(bad_text=bad_text):
                with self.assertRaises(SystemExit) as ctx:
                    self.mod.apply_readme(bad_text, "new\n")
                self.assertNotEqual(ctx.exception.code, 0)
                msg = str(ctx.exception)
                self.assertIn(start, msg)
                self.assertIn(end, msg)

    def test_apply_readme_missing_markers_includes_custom_markers(self) -> None:
        custom_start = "<!-- custom-start -->"
        custom_end = "<!-- custom-end -->"
        with mock.patch.dict("os.environ", {"MARKER_START": custom_start, "MARKER_END": custom_end}):
            with self.assertRaises(SystemExit) as ctx:
                self.mod.apply_readme("# Just title\n", "new\n")
            self.assertNotEqual(ctx.exception.code, 0)
            msg = str(ctx.exception)
            self.assertIn(custom_start, msg)
            self.assertIn(custom_end, msg)

    def test_empty_list_is_a_first_invite(self) -> None:
        html = self.mod.render_html([])
        wall = self.mod.render_wall([])
        self.assertIn("Be the first to appear here.", html)
        self.assertIn("Be the first to appear here.", wall)
        self.assertNotIn("<table>", wall)
        self.assertIn("<svg", self.mod.render_svg([]))

    def test_exclude_drops_logins_after_bots(self) -> None:
        people = self.mod.merge_people(
            [{"login": "alice", "name": "Alice"}, {"login": "bob", "name": "Bob"}],
            [{"login": "cara", "name": "Cara", "type": "User"}],
            limit=48,
            exclude="Bob, ghost",
        )
        self.assertEqual(
            [person["login"] for person in people],
            ["alice", "cara"],
        )

    def test_sticker_keeps_short_label_and_full_name(self) -> None:
        svg = self.mod.render_sticker_svg(
            {"login": "alice", "name": "Alice Very Long Example"}
        )
        self.assertIn(self.mod._short_label("Alice Very Long Example"), svg)
        self.assertIn('aria-label="Alice Very Long Example"', svg)
        self.assertIn("<title>Alice Very Long Example</title>", svg)
        self.assertNotEqual(
            self.mod._short_label("Alice Very Long Example"),
            "Alice Very Long Example",
        )

    def test_merged_pr_coauthors_join_the_wall(self) -> None:
        extras = self.mod.merged_pr_people(
            [
                {
                    "merged_at": "2026-09-07T08:27:53Z",
                    "user": {"login": "HeaTTap", "type": "User"},
                    "body": (
                        "Thanks\n\n"
                        "Co-authored-by: Bob <123+bob@users.noreply.github.com>\n"
                        "Co-authored-by: dependabot[bot] "
                        "<bot@users.noreply.github.com>\n"
                    ),
                }
            ]
        )
        people = self.mod.merge_people(
            [{"login": "owner", "name": "Owner"}], extras, limit=48
        )
        self.assertEqual(
            [person["login"] for person in people],
            ["owner", "HeaTTap", "bob"],
        )

    def test_caption_auto_uses_model_and_omits_junk(self) -> None:
        people = [{"login": f"u{i}", "name": f"User {i}"} for i in range(12)]
        env = {
            "CAPTION": "auto",
            "MODEL_API_KEY": "sk-test",
            "MODEL": "gpt-4o-mini",
        }
        with mock.patch.dict("os.environ", env, clear=False):
            self.mod._post_json = lambda *_a, **_k: {  # type: ignore[method-assign]
                "choices": [
                    {
                        "message": {
                            "content": (
                                '{"caption": "Twelve people keep py-harness honest."}'
                            )
                        }
                    }
                ]
            }
            self.assertEqual(
                self.mod.ask_caption(people, "YauhenBichel/py-harness"),
                "Twelve people keep py-harness honest.",
            )
            self.mod._post_json = lambda *_a, **_k: {  # type: ignore[method-assign]
                "choices": [{"message": {"content": '{"caption": "nsfw wall"}'}}]
            }
            self.assertEqual(
                self.mod.ask_caption(people, "YauhenBichel/py-harness"), ""
            )
            self.mod._post_json = lambda *_a, **_k: {  # type: ignore[method-assign]
                "choices": [
                    {
                        "message": {
                            "content": (
                                '{"caption": "The contributors wall showcases '
                                'the efforts of 12 dedicated individuals."}'
                            )
                        }
                    }
                ]
            }
            self.assertEqual(
                self.mod.ask_caption(people, "YauhenBichel/py-harness"), ""
            )
        wall = self.mod.render_wall(
            [{"login": "alice", "name": "Alice"}],
            caption="Twelve people keep py-harness honest.",
        )
        self.assertIn("Twelve people keep py-harness honest.", wall)
        self.assertEqual(self.mod.ask_caption(people[:3]), "")
        self.assertFalse(
            self.mod.caption_is_specific(
                "The contributors wall showcases the efforts of 2 dedicated individuals.",
                people[:2],
                "YauhenBichel/readme-contributors",
            )
        )
        self.assertTrue(
            self.mod.caption_is_specific(
                "Yauhen Bichel and HeaTTap keep readme-contributors current.",
                [
                    {"login": "YauhenBichel", "name": "Yauhen Bichel"},
                    {"login": "HeaTTap", "name": "HeaTTap"},
                ],
                "YauhenBichel/readme-contributors",
            )
        )

    def test_caption_reuses_specific_line_when_roster_matches(self) -> None:
        people = [
            {"login": "YauhenBichel", "name": "Yauhen Bichel"},
            {"login": "HeaTTap", "name": "HeaTTap"},
        ]
        line = "Yauhen Bichel and HeaTTap keep readme-contributors current."
        wall = self.mod.render_wall(people, format="html", caption=line)
        text = f"{self.mod.DEFAULT_START}\n{wall}{self.mod.DEFAULT_END}\n"
        env = {
            "CAPTION": "auto",
            "MODEL_API_KEY": "sk-test",
            "MODEL": "gpt-4o-mini",
        }

        def boom(*_a, **_k):
            raise AssertionError("model should not be called")

        with mock.patch.dict("os.environ", env, clear=False):
            self.mod._post_json = boom  # type: ignore[method-assign]
            self.assertEqual(
                self.mod.resolve_caption(
                    people, "YauhenBichel/readme-contributors", text
                ),
                line,
            )
            stock = self.mod.render_wall(
                people,
                format="html",
                caption=(
                    "The contributors wall showcases the efforts of "
                    "2 dedicated individuals."
                ),
            )
            stock_text = f"{self.mod.DEFAULT_START}\n{stock}{self.mod.DEFAULT_END}\n"
            seen: list[dict] = []

            def fake(_url, _key, payload):
                seen.append(payload)
                return {
                    "choices": [
                        {
                            "message": {
                                "content": (
                                    '{"caption": "Yauhen Bichel ships '
                                    'readme-contributors."}'
                                )
                            }
                        }
                    ]
                }

            self.mod._post_json = fake  # type: ignore[method-assign]
            self.assertEqual(
                self.mod.resolve_caption(
                    people, "YauhenBichel/readme-contributors", stock_text
                ),
                "Yauhen Bichel ships readme-contributors.",
            )
            self.assertEqual(seen[0]["temperature"], 0)
            extra = people + [{"login": "alice", "name": "Alice"}]
            self.assertEqual(
                self.mod.resolve_caption(
                    extra, "YauhenBichel/readme-contributors", text
                ),
                "Yauhen Bichel ships readme-contributors.",
            )
            self.assertEqual(len(seen), 2)

    def test_caption_drops_people_not_on_the_wall(self) -> None:
        people = [
            {"login": "alice", "name": "Alice Moss"},
            {"login": "bob", "name": "bob"},
        ]
        repo = "acme/demo"
        invents = self.mod.invents_people
        self.assertTrue(invents("Thanks @carol for demo.", people, repo))
        self.assertTrue(invents("See github.com/carol on demo.", people, repo))
        self.assertTrue(invents("Jane Doe and bob ship demo.", people, repo))
        self.assertFalse(invents("Alice Moss and @bob ship demo.", people, repo))
        self.assertFalse(invents("@acme keeps demo going with @alice.", people, repo))
        self.assertFalse(invents("Two people keep demo tidy.", people, repo))
        self.assertFalse(
            self.mod.caption_is_specific("Jane Doe keeps demo tidy.", people, repo)
        )
        self.assertTrue(
            self.mod.caption_is_specific("Alice Moss keeps demo tidy.", people, repo)
        )

    def test_fallback_caption_is_a_short_headcount(self) -> None:
        three = [{"login": "a"}, {"login": "b"}, {"login": "c"}]
        self.assertEqual(
            self.mod.fallback_caption(three, "acme/demo"), "3 people on demo."
        )
        self.assertEqual(
            self.mod.fallback_caption(three[:1], "acme/demo"), "1 person on demo."
        )
        self.assertEqual(
            self.mod.fallback_caption(three[:1], ""), "1 person on this wall."
        )
        self.assertEqual(self.mod.fallback_caption([], "acme/demo"), "")

    def test_caption_auto_falls_back_when_the_model_misses(self) -> None:
        people = [
            {"login": "alice", "name": "Alice Moss"},
            {"login": "bob", "name": "bob"},
        ]
        repo = "acme/demo"
        fallback = "2 people on demo."

        def reply(line: str):
            body = '{"caption": "%s"}' % line
            return lambda *_a, **_k: {"choices": [{"message": {"content": body}}]}

        def down(*_a, **_k):
            raise OSError("down")

        def never(*_a, **_k):
            raise AssertionError("model should not be called")

        no_key = {"CAPTION": "auto", "MODEL_API_KEY": "", "MODEL": "", "GITHUB_TOKEN": ""}
        with mock.patch.dict("os.environ", no_key, clear=False):
            with mock.patch.object(self.mod, "_post_json", never):
                self.assertEqual(self.mod.resolve_caption(people, repo), fallback)
        keyed = {"CAPTION": "auto", "MODEL_API_KEY": "sk-test", "MODEL": "gpt-4o-mini"}
        misses = [
            down,
            reply("Jane Doe and Alice Moss keep demo tidy."),
            reply("Thanks @carol for demo."),
            reply("The contributors wall showcases 2 dedicated individuals."),
            reply(""),
            lambda *_a, **_k: {"choices": []},
        ]
        with mock.patch.dict("os.environ", keyed, clear=False):
            for miss in misses:
                with mock.patch.object(self.mod, "_post_json", miss):
                    self.assertEqual(self.mod.resolve_caption(people, repo), fallback)
            with mock.patch.object(
                self.mod, "_post_json", reply("Alice Moss and bob keep demo tidy.")
            ):
                self.assertEqual(
                    self.mod.resolve_caption(people, repo),
                    "Alice Moss and bob keep demo tidy.",
                )
            with mock.patch.object(self.mod, "_post_json", never):
                self.assertEqual(self.mod.resolve_caption([], repo), "")
            wall =self.mod.render_wall(
                people, format="html", caption="Jane Doe keeps demo tidy."
            )
            text = f"{self.mod.DEFAULT_START}\n{wall}{self.mod.DEFAULT_END}\n"
            with mock.patch.object(self.mod, "_post_json", down):
                self.assertEqual(
                    self.mod.resolve_caption(people, repo, text), fallback
                )
        pinned = {"CAPTION": "Hand written.", "MODEL_API_KEY": "sk-test"}
        with mock.patch.dict("os.environ", pinned, clear=False):
            with mock.patch.object(self.mod, "_post_json", never):
                self.assertEqual(
                    self.mod.resolve_caption(people, repo), "Hand written."
                )

    def test_trigger_actor_is_added_when_api_lags(self) -> None:
        api = [{"login": "alice", "name": "Alice"}]
        extras = self.mod.trigger_people(actor="bob")
        people = self.mod.merge_people(api, extras, limit=48)
        self.assertEqual(
            people,
            [
                {"login": "alice", "name": "Alice"},
                {"login": "bob", "name": "bob"},
            ],
        )

    def test_trigger_bot_actor_is_ignored(self) -> None:
        api = [{"login": "alice", "name": "Alice"}]
        extras = self.mod.trigger_people(actor="github-actions[bot]")
        people = self.mod.merge_people(api, extras, limit=48)
        self.assertEqual(people, [{"login": "alice", "name": "Alice"}])

    def test_trigger_actor_already_listed_stays_one_row(self) -> None:
        api = [{"login": "alice", "name": "Alice"}]
        extras = self.mod.trigger_people(actor="alice")
        people = self.mod.merge_people(api, extras, limit=48)
        self.assertEqual(people, [{"login": "alice", "name": "Alice"}])

    def test_trigger_people_reads_pull_request_author(self) -> None:
        extras = self.mod.trigger_people(
            actor="owner",
            event={"pull_request": {"user": {"login": "HeaTTap", "type": "User"}}},
        )
        people = self.mod.merge_people(
            [{"login": "owner", "name": "Owner"}], extras, limit=48
        )
        self.assertEqual(
            [person["login"] for person in people],
            ["owner", "HeaTTap"],
        )

    def test_merged_pr_author_is_added_when_api_has_only_merger(self) -> None:
        api = [{"login": "owner", "name": "Owner"}]
        extras = self.mod.merged_pr_people(
            [
                {
                    "merged_at": "2026-09-07T08:27:53Z",
                    "user": {"login": "HeaTTap", "type": "User"},
                }
            ]
        )
        people = self.mod.merge_people(api, extras, limit=48)
        self.assertEqual(
            [person["login"] for person in people],
            ["owner", "HeaTTap"],
        )

    def test_merged_pr_bots_stay_off_the_wall(self) -> None:
        extras = self.mod.merged_pr_people(
            [
                {
                    "merged_at": "2026-09-01T00:00:00Z",
                    "user": {"login": "dependabot[bot]", "type": "Bot"},
                },
                {"user": {"login": "not-merged", "type": "User"}},
            ]
        )
        people = self.mod.merge_people(
            [{"login": "alice", "name": "Alice"}], extras, limit=48
        )
        self.assertEqual(people, [{"login": "alice", "name": "Alice"}])

    def test_list_people_adds_actor_and_merged_pr_without_live_api(self) -> None:
        def fake_get(url: str, _token: str) -> object:
            if "/contributors" in url:
                return [{"login": "alice", "type": "User"}]
            if url.endswith("/users/alice"):
                return {"name": "Alice", "type": "User"}
            if url.endswith("/users/bob"):
                return {"name": "Bob", "type": "User"}
            if url.endswith("/users/HeaTTap"):
                return {"name": "HeaTTap", "type": "User"}
            if url.endswith("/users/cara"):
                return {"name": "Cara", "type": "User"}
            if "/pulls?" in url:
                return [
                    {
                        "merged_at": "2026-09-07T08:27:53Z",
                        "user": {"login": "HeaTTap", "type": "User"},
                        "body": "Co-authored-by: Cara <cara@users.noreply.github.com>",
                    }
                ]
            raise AssertionError(url)

        self.mod._get = fake_get  # type: ignore[method-assign]
        env = {"GITHUB_ACTOR": "bob", "GITHUB_EVENT_PATH": ""}
        with mock.patch.dict("os.environ", env, clear=False):
            people = self.mod.list_people("owner/name", "token", limit=48)
        self.assertEqual(
            people,
            [
                {"login": "alice", "name": "Alice"},
                {"login": "bob", "name": "Bob"},
                {"login": "HeaTTap", "name": "HeaTTap"},
                {"login": "cara", "name": "Cara"},
            ],
        )

    def test_list_people_collects_recent_merged_titles_from_same_pages(self) -> None:
        calls: list[str] = []

        def fake_get(url: str, _token: str) -> object:
            calls.append(url)
            if "/contributors" in url:
                return [{"login": "alice", "type": "User"}]
            if url.endswith("/users/alice"):
                return {"name": "Alice Moss", "type": "User"}
            if "/pulls?" in url:
                return [
                    {
                        "merged_at": "2026-12-01T10:00:00Z",
                        "title": "feat: Wave   layout",
                        "user": {"login": "alice", "type": "User"},
                    },
                    {
                        "merged_at": None,
                        "title": "Closed without merge",
                        "user": {"login": "alice", "type": "User"},
                    },
                    {
                        "merged_at": "2026-12-09T10:00:00Z",
                        "title": "chore(deps): bump actions",
                        "user": {"login": "dependabot[bot]", "type": "Bot"},
                    },
                    {
                        "merged_at": "2026-12-05T10:00:00Z",
                        "title": "fix(caption): Fallback line",
                        "user": {"login": "alice", "type": "User"},
                    },
                ]
            raise AssertionError(url)

        self.mod._get = fake_get  # type: ignore[method-assign]
        recent: list[str] = []
        env = {"GITHUB_ACTOR": "", "GITHUB_EVENT_PATH": ""}
        with mock.patch.dict("os.environ", env, clear=False):
            people = self.mod.list_people("acme/demo", "token", limit=48, recent=recent)
        self.assertEqual(people, [{"login": "alice", "name": "Alice Moss"}])
        self.assertEqual(recent, ["Fallback line", "Wave layout"])
        self.assertEqual(sum("/pulls?" in url for url in calls), 1)
        self.assertFalse(any("check-runs" in url for url in calls))

    def test_merged_pr_titles_are_capped_and_safe(self) -> None:
        rows = [
            {
                "merged_at": f"2026-12-{day:02d}T00:00:00Z",
                "title": f"Item {day}",
                "user": {"login": "alice", "type": "User"},
            }
            for day in range(1, 10)
        ]
        rows.append(
            {
                "merged_at": "2026-12-20T00:00:00Z",
                "title": "nsfw thing",
                "user": {"login": "alice", "type": "User"},
            }
        )
        titles = self.mod.merged_pr_titles(rows)
        self.assertEqual(titles, ["Item 9", "Item 8", "Item 7", "Item 6", "Item 5"])
        self.assertEqual(self.mod.merged_pr_titles("not a list"), [])
        self.assertEqual(self.mod.title_hint("Add the wave layout"), "wave")
        self.assertEqual(self.mod.title_hint("fix ci"), "")

    def test_caption_gets_recent_work_and_never_invents_it(self) -> None:
        people = [
            {"login": "alice", "name": "Alice Moss"},
            {"login": "bob", "name": "bob"},
        ]
        repo = "acme/demo"
        titles = ["Caption fallback line", "Wave layout"]
        seen: list[dict] = []

        def reply(line: str):
            def fake(_url, _key, payload):
                seen.append(payload)
                body = json.dumps({"caption": line})
                return {"choices": [{"message": {"content": body}}]}

            return fake

        keyed = {"CAPTION": "auto", "MODEL_API_KEY": "sk-test", "MODEL": "gpt-4o-mini"}
        with mock.patch.dict("os.environ", keyed, clear=False):
            good = "Alice Moss shipped the Caption Fallback for demo."
            with mock.patch.object(self.mod, "_post_json", reply(good)):
                self.assertEqual(
                    self.mod.resolve_caption(people, repo, "", titles), good
                )
            sent = json.loads(seen[0]["messages"][1]["content"])
            self.assertEqual(sent["recent_work"], titles)
            self.assertIn("recent_work", seen[0]["messages"][0]["content"])
            fallback = "2 people on demo; latest work: caption."
            misses = [
                'Alice Moss shipped "Dark mode" for demo.',
                "The contributors wall showcases 2 dedicated individuals.",
                "Jane Doe shipped the wave layout for demo.",
            ]
            for line in misses:
                with mock.patch.object(self.mod, "_post_json", reply(line)):
                    self.assertEqual(
                        self.mod.resolve_caption(people, repo, "", titles), fallback
                    )
            quoted = 'Alice Moss shipped "Wave layout" for demo.'
            with mock.patch.object(self.mod, "_post_json", reply(quoted)):
                self.assertEqual(
                    self.mod.resolve_caption(people, repo, "", titles), quoted
                )
        no_key = {"CAPTION": "auto", "MODEL_API_KEY": "", "MODEL": "", "GITHUB_TOKEN": ""}
        with mock.patch.dict("os.environ", no_key, clear=False):
            self.assertEqual(
                self.mod.resolve_caption(people, repo, "", titles),
                "2 people on demo; latest work: caption.",
            )
            self.assertEqual(
                self.mod.resolve_caption(people, repo, "", ["fix ci"]),
                "2 people on demo.",
            )
            self.assertEqual(
                self.mod.resolve_caption(people, repo), "2 people on demo."
            )

    def test_private_repo_without_pull_permission_keeps_commit_authors(self) -> None:
        from io import StringIO
        from urllib.error import HTTPError

        def fake_get(url: str, _token: str) -> object:
            if "/contributors" in url:
                return [{"login": "alice", "type": "User"}]
            if url.endswith("/users/alice"):
                return {"name": "Alice", "type": "User"}
            if "/pulls?" in url:
                raise HTTPError(url, 403, "Forbidden", None, None)  # type: ignore[arg-type]
            raise AssertionError(url)

        self.mod._get = fake_get  # type: ignore[method-assign]
        env = {"GITHUB_ACTOR": "", "GITHUB_EVENT_PATH": ""}
        with mock.patch.dict("os.environ", env, clear=False), mock.patch(
            "sys.stderr", new_callable=StringIO
        ) as err:
            people = self.mod.list_people("owner/private", "token", limit=48)
        self.assertEqual(people, [{"login": "alice", "name": "Alice"}])
        self.assertIn("::warning::", err.getvalue())
        self.assertIn("pull-requests: read", err.getvalue())

    def test_other_pull_api_errors_still_fail_the_run(self) -> None:
        from urllib.error import HTTPError

        def fake_get(url: str, _token: str) -> object:
            if "/contributors" in url:
                return [{"login": "alice", "type": "User"}]
            if url.endswith("/users/alice"):
                return {"name": "Alice", "type": "User"}
            if "/pulls?" in url:
                raise HTTPError(url, 500, "Server Error", None, None)  # type: ignore[arg-type]
            raise AssertionError(url)

        self.mod._get = fake_get  # type: ignore[method-assign]
        env = {"GITHUB_ACTOR": "", "GITHUB_EVENT_PATH": ""}
        with mock.patch.dict("os.environ", env, clear=False):
            with self.assertRaises(HTTPError):
                self.mod.list_people("owner/private", "token", limit=48)

    def test_merged_prs_follow_second_page_for_another_author(self) -> None:
        def fake_get(url: str, _token: str) -> object:
            if "/contributors" in url:
                if url.endswith("page=2"):
                    return []
                return [{"login": "owner", "type": "User"}]
            if url.endswith("/users/owner"):
                return {"name": "Owner", "type": "User"}
            if url.endswith("/users/HeaTTap"):
                return {"name": "HeaTTap", "type": "User"}
            if "/pulls?" in url:
                if url.endswith("page=1"):
                    return [
                        {
                            "merged_at": "2026-09-01T00:00:00Z",
                            "user": {"login": "owner", "type": "User"},
                        }
                    ] * 100
                if url.endswith("page=2"):
                    return [
                        {
                            "merged_at": "2026-09-07T08:27:53Z",
                            "user": {"login": "HeaTTap", "type": "User"},
                        }
                    ]
                return []
            raise AssertionError(url)

        self.mod._get = fake_get  # type: ignore[method-assign]
        with mock.patch.dict(
            "os.environ", {"GITHUB_ACTOR": "", "GITHUB_EVENT_PATH": ""}, clear=False
        ):
            people = self.mod.list_people("owner/name", "token", limit=100)
        self.assertEqual(
            [person["login"] for person in people],
            ["owner", "HeaTTap"],
        )

    def test_contributors_follows_second_page(self) -> None:
        def fake_get(url: str, _token: str) -> object:
            if "/contributors" in url:
                if url.endswith("page=1"):
                    return [{"login": f"u{i}", "type": "User"} for i in range(100)]
                if url.endswith("page=2"):
                    return [{"login": "HeaTTap", "type": "User"}]
                return []
            if "/users/" in url:
                login = url.rsplit("/", 1)[-1]
                return {"name": login, "type": "User"}
            if "/pulls?" in url:
                return []
            raise AssertionError(url)

        self.mod._get = fake_get  # type: ignore[method-assign]
        with mock.patch.dict(
            "os.environ", {"GITHUB_ACTOR": "", "GITHUB_EVENT_PATH": ""}, clear=False
        ):
            people = self.mod.list_people("owner/name", "token", limit=101)
        logins = [person["login"] for person in people]
        self.assertEqual(len(logins), 101)
        self.assertEqual(logins[0], "u0")
        self.assertEqual(logins[-1], "HeaTTap")

    def test_contributors_repo_wins_over_github_repository(self) -> None:
        """Actions ignores GITHUB_REPOSITORY in a composite env block."""
        seen: list[str] = []

        def people(repo: str, _token: str, limit: int = 48, exclude: str = "", recent=None):
            seen.append(repo)
            return []

        self.mod.list_people = people  # type: ignore[method-assign]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            start = self.mod.DEFAULT_START
            end = self.mod.DEFAULT_END
            readme.write_text(f"{start}\n{end}\n", encoding="utf-8")
            env = {
                "GITHUB_WORKSPACE": str(root),
                "GITHUB_REPOSITORY": "this/repo",
                "CONTRIBUTORS_REPO": "YauhenBichel/py-harness",
                "FORMAT": "html",
            }
            old = {key: __import__("os").environ.get(key) for key in env}
            try:
                for key, value in env.items():
                    __import__("os").environ[key] = value
                with mock.patch("sys.stdout", new=StringIO()):
                    self.mod.main()
            finally:
                for key, value in old.items():
                    if value is None:
                        __import__("os").environ.pop(key, None)
                    else:
                        __import__("os").environ[key] = value
        self.assertEqual(seen, ["YauhenBichel/py-harness"])

    def test_check_mode_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            start = self.mod.DEFAULT_START
            end = self.mod.DEFAULT_END
            readme.write_text(f"{start}\n{end}\n", encoding="utf-8")
            env = {
                "GITHUB_WORKSPACE": str(root),
                "GITHUB_REPOSITORY": "owner/name",
                "FORMAT": "html",
                "CHECK": "true",
            }
            old = {key: __import__("os").environ.get(key) for key in env}

            def people(_repo: str, _token: str, limit: int = 48, exclude: str = "", recent=None):
                return [{"login": "alice", "name": "Alice"}]

            self.mod.list_people = people  # type: ignore[method-assign]
            self.mod.fetch_avatars = lambda *_a, **_k: {}  # type: ignore[method-assign]
            try:
                for key, value in env.items():
                    __import__("os").environ[key] = value
                with mock.patch("sys.stdout", new=StringIO()):
                    code = self.mod.main()
            finally:
                for key, value in old.items():
                    if value is None:
                        __import__("os").environ.pop(key, None)
                    else:
                        __import__("os").environ[key] = value
            self.assertEqual(code, 1)
            self.assertEqual(readme.read_text(encoding="utf-8"), f"{start}\n{end}\n")
