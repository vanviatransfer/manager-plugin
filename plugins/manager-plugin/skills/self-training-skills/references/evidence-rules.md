# Evidence rules

Apply these to every proposed change in Train mode.

- **When a lesson may change a rule or a default:** only on
  - the owner's explicit instruction, quoted with its date; or
  - at least 2 independent records in the same direction, with no contradicting record since.
- **Confounded.** A record that changed several things at once (tagged `confounded`, or visibly
  so) supports nothing on its own.
- **Contradiction.** A record that contradicts an active lesson demotes it back to `hypothesis`;
  rules citing it become revert or rewording candidates.
- **The owner judges quality.** Where the owner judges the output's quality, measurements never
  override an owner verdict.
- **A single record** is "not established": it may become a `hypothesis` lesson, never a rule.
- **Verifier outcome.** A lesson backs a rule only when its evidence cites a verifier outcome (a
  review finding, a test or validation result, an owner verdict, as dated records rows or an
  owner quote; `lessons-format.md`); a `hypothesis` never does. `check` reports a rule that
  breaks this.
- **Stale lessons.** For each `stale lesson` line of `stats`, propose to keep, re-confirm (a new
  supporting record) or retire it. Nothing is retired without the owner's choice or, by default
  and never for an `owner-reported` lesson, the agreement `auto-train.md` describes.
- **Expected effects.** A changelog entry whose expected effect didn't show in the records since
  is a revert candidate; one whose `revert if` signal showed is proposed for revert.
- **Not exercised.** An entry whose trigger never occurred in the records since is not exercised:
  no revert candidate on that evidence; recheck it at the next training.
- **Declined.** For each proposal the owner did not choose when asked (one they deferred, or an
  `open` item of `auto-train.md`, is not declined), Train appends one `owner-reported` lesson in
  step 7: "Don't propose <the change> again; offer it only with records since <YYYY-MM-DD> that
  support it", with the owner's words as evidence (`owner: "<their reply>", <YYYY-MM-DD>`).
  Step 6 offers a declined proposal again only on such new records, and says that it was
  declined and which records are new.
- **Sources.** A `sourced` lesson may seed a rule at creation (until the first training; after
  it, the rule needs a verifier outcome); training promotes it to `observed` only on records as
  above.
