# stuff

Small scripts and one-off analyses.

## oca-migration-stats

How far has the [OCA](https://github.com/OCA) migration to a new Odoo version
come, compared with the previous version at the same point in the year?

```sh
python3 oca-migration-stats/oca_migration_stats.py 19.0@2025-12-18 20.0@2026-12-18
```

For each `BRANCH@DATE` the script looks at every OCA repo and counts:

- **addons**: `<addon>/__manifest__.py` files in that branch as of the last
  commit before the date. This counts every addon, including ones marked
  `installable: False`.
- **PRs**, from GitHub search: merged into the branch before the date, merged
  with "MIG" in the title, opened before the date, **open on the date**
  (opened before it and not closed or merged until it), and opened before the
  date but still open today.

It needs only Python 3 and a logged-in [GitHub CLI](https://cli.github.com/).
A run takes a few minutes and about 550 API calls per branch.
`--per-repo` lists addons per repo. `--json FILE` saves everything.
`--include-archived` also counts repos that are archived today (left out by default).

### Result on 2026-12-18

| | 19.0 on 2025-12-18 | 20.0 on 2026-12-18 |
|---|---:|---:|
| addons | 202 | 394 |
| repos with addons | 71 | 76 |
| merged PRs | 145 | 534 |
| merged MIG PRs | 127 | 345 |
| PRs opened | 675 | 1977 |
| **open on the date** | **453** | **1317** |
| of those still open today | 45 | 1296 |

Odoo 20 has about twice as many addons as Odoo 19 did a year earlier. The review
backlog is far larger, though: on the same day of the year 1317 PRs were open
against 20.0, nearly three times the 453 against 19.0. For 19.0, 408 of those
453 have been closed or merged since.

### Caveats

- The repo list is today's. Repos that were renamed or deleted since then are missed.
- The commit date decides what is "before the date". A commit authored earlier
  but merged later can be counted too early.
- Odoo 19 and 20 were not necessarily released on the same day of the year,
  so a branch can have had a head start.
