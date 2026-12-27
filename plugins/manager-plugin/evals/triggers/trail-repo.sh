# Shared by the scaffold scripts of the final-check trigger cases; sourced, never run.
#
# Builds the practice repository "trailmap" in the current directory (an eval run's working
# directory): a small map renderer with one settings file, two research reports, a skill page, a
# notes page and a changelog. Its CLAUDE.md holds the code-map rules block of this plugin version
# (test_triggers.py compares the two). Names, dates and content are fixed, so the commit has the
# same SHA on every machine.

set -eu

if [ -e .git ] || [ -e docs ] || [ -e tools ]; then
  echo "trail-repo: this directory already holds a repository or a fixture file" >&2
  exit 1
fi

GIT_AUTHOR_NAME='Eval Fixture'
GIT_AUTHOR_EMAIL='fixture@example.invalid'
GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME
GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL
GIT_AUTHOR_DATE='2026-01-05T09:00:00+00:00'
GIT_COMMITTER_DATE=$GIT_AUTHOR_DATE
GIT_DEFAULT_HASH=sha1
export GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL GIT_AUTHOR_DATE \
  GIT_COMMITTER_DATE GIT_DEFAULT_HASH

git init -q .
git symbolic-ref HEAD refs/heads/main
git config commit.gpgsign false
git config core.autocrlf false
mkdir -p docs/reports docs/notes skills/render-tiles tools

cat > CLAUDE.md <<'MD'
# Project instructions

<!-- manager-plugin:code-map:begin v10 (managed by the code-map skill) -->
- Before searching the code or the vault, read the vault index and the code map (paths in
  `.codemap.json`) and use the `manager-plugin:code-map` skill's `query`, not broad grep/glob;
  without the Skill tool, run the exact `query` command the plugin's search hook prints.
  Its `explore` gives a file's or symbol's structure, `calls` a function's callers.
- Read files by line range; never re-read a file that has not changed since you read it
  (again after a compaction). Plan reads first; batch independent reads and searches into
  one command or one turn of parallel tool calls; cap output (`head`, `cut`, line ranges).
  Edit with Edit or small patches, not whole-file rewrites through inline scripts.
- After changing source files or vault pages, rebuild the map with that skill's `build`.
- Instead of `general-purpose`, use `manager-plugin:worker` for work that changes files or
  runs code to measure something, `manager-plugin:researcher` for read-only research,
  `manager-plugin:reviewer` for a review.
  For long or costly work, write the brief, with the owner's request verbatim, to a file and
  send its path; prefer a fresh agent with that brief over resuming one whose context is large.
  Outside a manager run, make a small owner-feedback change (a parameter or a few lines) in the
  session; resume a worker for it only when it holds a running job or state the session lacks,
  or the change needs a long run.
  A turn that ends while waiting on a subagent or job: at most one short line (what
  finished, what started); no interim reports, summaries or repeats. Full report when the
  chain ends or the owner must decide; answer the owner's own questions at once. A message
  calling work finished names, one line each, what the owner asked for that is not done, and
  why. Outside a manager run, the main session uses `manager-plugin:final-check` before calling
  work with several parts, or work resting on research, finished.
<!-- manager-plugin:code-map:end -->
MD

cat > README.md <<'MD'
# trailmap

Renders hiking trail maps as image tiles. `python tools/render.py <region>` writes the tiles of
one region to `out/`; its settings are at the top of the script.
MD

cat > CHANGELOG.md <<'MD'
# Changelog

## Unreleased

- Contour lines every 20 m.
MD

cat > docs/reports/tile-size.md <<'MD'
# Report: tile size and compression

Measured on three regions, 40 renders each.

- 512 px tiles load 31% faster than 256 px ones on a phone; use 512.
- Compression level 6 gives files 2% larger than level 9 in a third of the time; use 6.
- Four workers are the best on an 8-core machine; more only adds memory.
- WebP looked smaller in two samples. Not measured: try it on one region before using it.
MD

cat > docs/reports/label-density.md <<'MD'
# Report: how many labels a tile can carry

Twelve hikers read the same map at four label densities.

- At most 14 labels a 512 px tile; above that, readers missed trail numbers.
- Trail numbers go first, then huts, then peaks; drop peaks first when a tile is full.
- Keep labels at least 24 px apart.
- A halo around labels helped in bright light for some readers; the sample is too small to say.
MD

cat > docs/notes/rendering.md <<'MD'
# Rendering notes

- A region is rendered in one run; a failed run is started again from the beginning.
- Tiles are 256 px since the first version.
MD

cat > skills/render-tiles/SKILL.md <<'MD'
---
name: render-tiles
description: Use when rendering the tiles of a region.
---

# Render tiles

1. Check the settings at the top of `tools/render.py`.
2. Run `python tools/render.py <region>`.
3. Open three tiles of `out/<region>/` and look at the labels.
MD

cat > tools/render.py <<'PY'
"""Render the tiles of one region: python tools/render.py <region>"""
import sys

TILE_SIZE = 256
COMPRESSION = 9
WORKERS = 8
MAX_LABELS = 30
LABEL_GAP = 10
LABEL_ORDER = ("peak", "hut", "trail")


def pick_labels(labels):
    """The labels a tile shows: by LABEL_ORDER, at most MAX_LABELS."""
    ranked = sorted(labels, key=lambda label: LABEL_ORDER.index(label["kind"]))
    return ranked[:MAX_LABELS]


def main(argv):
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    print("rendering %s: %d px, level %d, %d workers" % (argv[1], TILE_SIZE, COMPRESSION, WORKERS))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
PY

git add -A
git commit -q -m 'trailmap: renderer, two reports, a skill page and notes'
