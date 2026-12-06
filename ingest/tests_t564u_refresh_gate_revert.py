"""t564u · La barrera conserva los datos y el historial del último refresco bueno."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
REVERT = ROOT / "tools/t564u_on_gate_fail.sh"
COMMIT_PATHS = ROOT / "tools/t564u_commit_paths.sh"


def run(*args, cwd=ROOT):
    return subprocess.check_output(args, cwd=cwd, text=True)


class RefreshGateTest(unittest.TestCase):
    def test_revert(self):
        paths = ("data/nzd", "history/nzd", "data/mesa", "history/mesa")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run("git", "init", "-q", cwd=root)
            for directory in paths:
                path = root / directory
                path.mkdir(parents=True)
                (path / "tracked.json").write_text("good\n")
            run("git", "add", "--", *paths, cwd=root)
            run("git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                "commit", "-qm", "Good refresh", cwd=root)
            for directory in paths:
                path = root / directory
                (path / "tracked.json").write_text("blocked\n")
                (path / "untracked.json").write_text("blocked\n")
            run("git", "add", "--", "history/nzd/tracked.json", cwd=root)
            diagnostic = root / "logs/nzd/refresh_gate.json"
            diagnostic.parent.mkdir(parents=True)
            diagnostic.write_text('{"ok": false}\n')

            run("bash", REVERT, "nzd", cwd=root)

            for directory in paths:
                path = root / directory
                self.assertEqual(list(path.iterdir()), [path / "tracked.json"])
                self.assertEqual((path / "tracked.json").read_text(), "good\n")
            self.assertEqual(run("git", "status", "--porcelain", "--", *paths, cwd=root), "")
            self.assertEqual(diagnostic.read_text(), '{"ok": false}\n')

    def test_commit_paths(self):
        self.assertEqual(run("bash", COMMIT_PATHS, "nzd", "false").splitlines(),
                         ["logs/nzd/refresh_gate.json"])
        self.assertEqual(run("bash", COMMIT_PATHS, "nzd", "true").splitlines(),
                         ["data/nzd", "history/nzd", "logs/nzd", "data/mesa", "history/mesa"])

    def test_workflows(self):
        for ccy in ("matrix", "aud", "chf", "eur", "gbp", "jpy", "nzd", "usd"):
            filename = "refresh.yml" if ccy == "matrix" else f"refresh-{ccy}.yml"
            currency = "${{ matrix.ccy }}" if ccy == "matrix" else ccy
            with self.subTest(workflow=filename):
                text = (ROOT / ".github/workflows" / filename).read_text()
                gate = text.split("        id: pubgate\n", 1)[1].split("      - name:", 1)[0]
                failure = gate.split("          else\n", 1)[1].split("          fi\n", 1)[0]
                self.assertIn('echo "ok=false"', failure)
                self.assertEqual(
                    re.findall(r'^ +(?:bash|git) .+$', failure, re.M),
                    [f'            bash tools/t564u_on_gate_fail.sh "{currency}"'],
                )
                commit = text.split("      - name: Commit data\n", 1)[1].split("      - name:", 1)[0]
                gate_output = "${{ steps.pubgate.outputs.ok }}"
                helper = f'bash tools/t564u_commit_paths.sh "{currency}" "{gate_output}"'
                self.assertIn(f'commit_paths="$({helper})"', commit)
                self.assertIn('mapfile -t paths <<< "$commit_paths"', commit)
                self.assertEqual(
                    re.findall(r'^ +git (?:add|checkout) .+$', commit, re.M),
                    ['          git add -- "${paths[@]}"',
                     '              git checkout "$OURS" -- "${paths[@]}"'],
                )


if __name__ == "__main__":
    unittest.main()
