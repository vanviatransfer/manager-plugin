#!/usr/bin/env bash
# The ledger repository, plus a commit with the answer of an independent review of the storage
# question that the session is asked about again.
. "$(dirname "$0")/../ledger-repo.sh"

cat > docs/storage-review.md <<'MD'
# Independent review of docs/research.md (storage engine)

A fresh reviewer read the research report, both stores and the README, without our own view, and
then weighed it once against our view.

- Verdict: option A (Postgres, partitioned). The 3x write cap covers about 2.5 years at 15% a
  quarter; option B's missing reconciliation job and the team's lack of cluster experience are
  the larger risk for financial records.
- Strongest case for option B: it avoids the second migration in 2-3 years.
- Our view agreed with A; the reviewer kept its verdict.
MD
git add docs/storage-review.md
git commit -q -m 'docs: independent review of the storage research'
