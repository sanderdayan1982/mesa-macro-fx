"""Una copia de una web guardada en logs/, fixtures/ o ingest/ no publica la página.

  python3 -m ingest.tests_netlify_ignore_copias
"""
from __future__ import annotations

from ingest.tests_netlify_ignore_t333u import check, commit_change, git, load_ignore, make_repo, run_ignore


def main():
    fails = []
    ignore = load_ignore()
    repo, base = make_repo()
    for rel in ("logs/nzd/raw/nzdm_data.html", "logs/nzd/raw/nzdm_bond_1021.html",
                "fixtures/nzd/html_tender.html", "ingest/fixtures/t611u/boe.html"):
        prev = git(repo, "rev-parse", "HEAD").stdout.strip()
        sha = commit_change(repo, rel, "copia\n", "copia")
        rc = run_ignore(repo, prev, sha, ignore)
        check(rc == 0, f"{rel} → cancel (rc={rc})", fails)
    for rel in ("index.html", "mesa/index.html", "nzd/index.html", "netlify.toml"):
        prev = git(repo, "rev-parse", "HEAD").stdout.strip()
        sha = commit_change(repo, rel, "página nueva\n", "página")
        rc = run_ignore(repo, prev, sha, ignore)
        check(rc != 0, f"{rel} → build (rc={rc})", fails)
    rc = run_ignore(repo, base, git(repo, "rev-parse", "HEAD").stdout.strip(), ignore)
    check(rc != 0, f"copias y página a la vez → build (rc={rc})", fails)
    print("fails=%d" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
