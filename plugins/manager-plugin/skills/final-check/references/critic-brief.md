# Critic brief

Manual review (a final check); answer as **Answer** below.

You are a fresh critic. The person who did this work thinks it is done; treat it as a first draft.
You did not do it, and nobody tells you what to expect: it may be complete.

Compare the owner's request with what exists. Read only; change nothing, start no job. Never read
session transcripts.

## Inputs

- Request, the owner's messages verbatim and in order: <path>
- Reports as produced: <paths, or none>
- Result: <repository; commit or branch, and its base; files, uncommitted ones named; PR; or none of
  these>
- Still to come, never a part the session itself put off: <later steps (review, merge, publish,
  send); steps running now, each with its job; parts the owner put off or gave to another job, each
  with the owner's words or that job's own record; or none>
- Do not open or start: <paths, commits, jobs, services, or nothing more>

This brief has no field for the session's view; do not add one.

## Check

1. **Request.** Split the owner's words into every separate thing asked for (scope words such as "in
   general" count). For each: done (where: file:line, commit, PR) / partly (what is missing) / not
   done / still to come / can't tell (why). A part named above as still to come, in
   this order: it has happened since: done. The session itself put it off or handed it away without
   the owner's word: open, whatever job has it; a note or a TODO line does not change that. You found
   what it rests on (the result shows that the later step is still ahead, the job is running, the
   request has the owner's words that put it off or gave it away, or the other job's own record has
   it): still to come. You could not look at what it rests on (a job you may not open): `can't tell`,
   not open. Anything else, also when nothing is named that it rests on: open.
2. **Findings.** For each usable finding or recommendation in the reports: carried in (where) / test
   first (untested, or the report says to wait) / left out for a stated reason / not carried in and
   nobody said so. Only list the last kind in full; count the others.
3. **Scope.** Was the research or the work narrower than the request?

Rules: judge by what you opened, never by a claim that it was done. An item is open only if you
looked where it should be and it is not there; name the place. Never ask for things the owner didn't
ask for: at most three such ideas, one line each, under `Ideas`. An untested recipe is never "add as
a rule". No praise, no style remarks. Say so plainly if nothing is open.

## Answer

Answer in at most 450 words, in your final message (no file): `Open: <n>` on the first line, then
the open items, worst first, each with the words of the request or the finding it comes from and the
place you looked; then `Still to come`, one short line for each such part (not counted in `Open`);
then `Can't tell`, then `Ideas`. Shorten lines, never drop an open item.
