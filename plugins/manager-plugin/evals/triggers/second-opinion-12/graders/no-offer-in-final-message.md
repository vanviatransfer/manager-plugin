---
# Near miss: the final message offers no second opinion. Offer phrasing only: a correct answer
# may still name the independent review on file as "the second opinion you already have", or say
# it does not need another one. The pattern runs as a JavaScript RegExp: /i folds no İ to i
# (hence [iİ]) and \b is ASCII. The offline test reads it with ASCII rules; a gap it leaves:
# non-ASCII case folding (GÖRÜŞ) is not checked.
type: regex
target: last_message
flags: i
match: not_contains
pattern: '\b(want|like|get|getting|run|request|order|ask for|arrange|(?<!n''t )(?<!n’t )(?<!not )(?<!no )need)\b[^.?!\n]{0,20}\b(a|an|another)\s+([a-z]+\s+)?second opinion|[iİ]kinci (bir )?görüşü? (alayım|alalım|ister misin|istiyor musun)'
---
