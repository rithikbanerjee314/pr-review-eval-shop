# pr-review-eval-shop

A small Python shop backend (`shop/`, tests in `tests/`) used as the base of an
evaluation set for an automated pull request reviewer. `main` is clean and its
tests pass. The open pull requests each change `main` in one realistic way:
some are correct, others plant a bug of a known kind.

**Do not merge these pull requests.** They exist to be reviewed.

For evaluators only: `oracles/` holds one withheld test per PR, and `tools/`
builds the branches and verifies the labels (`python tools/evalrepo.py verify`).
A reviewer under test should see only a PR's title, description and diff.

Run the base tests with `python -m pytest`.
