# Knowledge Graph Applied

### This is a clone

All credit is due to the original authors, not me.

This fork adapts and extends the original work.

Confirmed the preferred GitHub fork pattern: retain the author’s repo as upstream for attribution and sync, keep the user’s fork as origin for active changes, and avoid removing or replacing the author’s remote identity while still allowing the fork to evolve independently.

forked from alenegro81/knowledge-graphs-and-llms-in-action

I have made changes to the fork as I work through the book.

## Shared Python environment

Install the root orchestrator, SQLMesh, and related utilities into an existing
Python 3.11+ virtual environment from the repository root:

```sh
python -m pip install -r requirements.txt
```

The root `pyproject.toml` remains available for the Poetry-managed
orchestrator; keep its shared dependency constraints aligned with
`requirements.txt`. Chapter-specific requirements are for their separate
examples.
