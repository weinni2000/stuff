#!/usr/bin/env python3
"""Compare how far the OCA migration to a new Odoo version has come.

For each Odoo branch and cut-off date it reports:
  * addons: number of `<addon>/__manifest__.py` files in the branch of every
    OCA repo, as of the last commit before the cut-off date
  * PR counts from GitHub search: merged, merged with "MIG" in the title,
    opened, open on the date (still open now, or closed/merged after it),
    and still open now

Requires the GitHub CLI (`gh`), logged in. Uses roughly 2 API calls per OCA
repo and branch (about 550 per branch), well under the 5000/hour limit.

Usage:
  oca_migration_stats.py 19.0@2025-12-18 20.0@2026-12-18
  oca_migration_stats.py --include-archived --per-repo 20.0@2026-12-18
"""
import argparse
import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

MANIFEST = re.compile(r"[^/]+/__manifest__\.py")


def gh_api(path, *args):
    r = subprocess.run(["gh", "api", *args, path], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout else None


def oca_repos(include_archived):
    out = subprocess.run(
        ["gh", "api", "--paginate", "orgs/OCA/repos",
         "--jq", ".[] | [.name, .archived] | @tsv"],
        capture_output=True, text=True, check=True).stdout
    repos = [line.split("\t") for line in out.splitlines()]
    return sorted(n for n, archived in repos
                  if include_archived or archived == "false")


def addons_in(repo, branch, until):
    commits = gh_api(f"repos/OCA/{repo}/commits?sha={branch}&until={until}&per_page=1")
    if not commits:  # branch missing, or empty before the date
        return 0
    tree_sha = commits[0]["commit"]["tree"]["sha"]
    tree = gh_api(f"repos/OCA/{repo}/git/trees/{tree_sha}?recursive=1")
    if not tree:
        return 0
    return sum(1 for e in tree["tree"] if MANIFEST.fullmatch(e["path"]))


def search_count(query):
    time.sleep(2.5)  # search API: 30 requests/minute
    res = gh_api("search/issues", "-X", "GET", "-f", f"q={query}", "-f", "per_page=1")
    return res["total_count"] if res else None


def pr_counts(branch, date):
    base = f"org:OCA is:pr base:{branch}"
    still_open = search_count(f"{base} is:open created:<{date}")
    closed_later = search_count(f"{base} is:closed created:<{date} closed:>={date}")
    return {
        "merged PRs": search_count(f"{base} is:merged merged:<{date}"),
        "merged MIG PRs": search_count(f"{base} is:merged merged:<{date} MIG in:title"),
        "PRs opened": search_count(f"{base} created:<{date}"),
        "open on the date": still_open + closed_later,
        "of those still open today": still_open,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("targets", nargs="+", metavar="BRANCH@DATE",
                   help="e.g. 20.0@2026-12-18 (counted up to the start of that day, UTC)")
    p.add_argument("--include-archived", action="store_true",
                   help="also count repos archived today")
    p.add_argument("--per-repo", action="store_true", help="print addons per repo")
    p.add_argument("--json", metavar="FILE", help="write all results to FILE")
    args = p.parse_args()

    repos = oca_repos(args.include_archived)
    print(f"{len(repos)} OCA repos")
    results = {}
    for target in args.targets:
        branch, date = target.split("@")
        until = f"{date}T00:00:00Z"
        with ThreadPoolExecutor(8) as ex:
            per_repo = dict(zip(repos, ex.map(lambda r: addons_in(r, branch, until), repos)))
        stats = {
            "addons": sum(per_repo.values()),
            "repos with addons": sum(1 for n in per_repo.values() if n),
            **pr_counts(branch, date),
        }
        results[target] = {"stats": stats, "per_repo": per_repo}
        print(f"\n{branch} as of {date}")
        for k, v in stats.items():
            print(f"  {k:28} {v}")
        if args.per_repo:
            for repo, n in sorted(per_repo.items(), key=lambda x: -x[1]):
                if n:
                    print(f"    {repo:36} {n}")
    if args.json:
        with open(args.json, "w") as f:
            json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
