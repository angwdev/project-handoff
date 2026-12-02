# Owner questions (`handoff/QUESTIONS.md`)

Load this when going through open owner questions or recording answers.

When the owner asks to go through the open questions:
1. Read the file's own header for its rules and the "Open on <date>" line listing what's open.
2. Asked to go "one by one": ask a single question per turn in plain chat text (the question,
   the options with the recommended one first and marked, one clause of why), numbered "(n of N)".
   Don't use `clarify` for this, nor for a BATCH of independent decisions with long option texts (phase order +
   several plan questions): the form times out while the owner reads, and each timeout ends the turn and makes
   him say "again". Send a numbered chat list instead (lettered options, recommended first, answer format
   "1a 2a 3a"). Keep `clarify` for one short, urgent choice (a go/no-go, a name). If a `clarify` call did time
   out, start nothing it gates and re-ask the same questions in chat unchanged; don't move on.
   Put the next question in the same reply that confirms the previous answer was recorded.
3. Every answer, before asking the next question, in the same turn:
   - add the owner's reply verbatim as an indented line under the question;
   - update the "Open on" line to drop it;
   - append `- <date '+%Y-%m-%d %H:%M'> <ID> <option>: <what it means concretely>` under
     "Answered", with "(Interpretation of the free-form answer.)" whenever the reply wasn't a
     bare option letter.
4. Shapes of reply that need more than recording an option:
   - An option plus an add-on ("a + reconsider the size"): ask one follow-up with concrete choices
     and their costs, then record both replies under the question.
   - An option with an exception ("a, except images"): record it as "a, with one exception" and
     spell out what the exception means in practice (what breaks or changes because of it, and
     any link it adds back).
   - One reply that also answers a later question (a backup rule given for both servers):
     record it under every question it settles and drop each from "Open on"; say which ones.
   - A reply that opens a new choice ("another S3 service" with no provider named): add it as a
     new question with the next free ID, options and a recommendation, add it to "Open on", and
     ask it together with the next question.
   - An answer that makes conditional questions moot ("D9, D13 only if S1 = b"): note that on
     the "Open on" line instead of deleting them.
   - A later discussion that reverses part of an answered decision (a new CI design that undoes
     "prod builds itself"): add it as a new question with its own ID whose heading names the answer it
     reopens and the parts that stay, record the reply, and in its meaning line list every knock-on
     effect on other answers (now moot, reinterpreted, revived). Add revived questions under new IDs
     and ask them next; then rewrite START HERE's next step for the new plan revision.
   Free-form replies ("add both as options", a URL): turn them into a concrete reading
   ("both, chosen in config: ..."), record it, and state the reading in one line so the owner
   can correct it. A URL as the reply: if it is literally one option's value (an origin, a hostname),
   it IS that option, so record it without fetching; otherwise fetch it first and map it onto the options.
   It often confirms an option rather than adding a new one.
5. Verify factual claims in a question (licences, versions) when the owner pushes back with a
   source. Check the specific subdirectory for its own LICENSE: a monorepo README saying
   "SDKs are MIT" doesn't apply to an SDK folder that has no LICENSE file of its own.
6. Answers that change a
   file right away (a date to set, rows to add) get done after the last question. When copying
   text from a study into docs, make it agree with the answers just given (drop what an answer
   rejected, mark what it deferred).
7. Finally, list the parts of the file's "change the plan or docs it touches" rule that aren't
   done yet (PLAN.md, DECISIONS.md, values only the owner has, such as a path), and ask before
   doing the larger ones. When doing them: lasting answers become new numbered DECISIONS rows
   (group related answers into one row, cite the question IDs in the Reason column) and their
   "Open" item is removed; PLAN.md changes go to the exact milestone bullets; flag any exit
   criteria you had to write fresh so the owner checks them. Then grep the stream's START HERE
   and other docs for text the answers made stale ("before X is answered", "N entries",
   "record them from NN"), fix it, `log`, `render`, `check`, and run the project's check command.
8. A reply that was meant to carry a value but doesn't (a placeholder pasted instead of a path):
   don't guess and don't write it anywhere. Search for candidates (`find ~ -maxdepth 7 -type d
   -iname '*<name>*'`), report what each holds, and ask the owner which one.
9. Showing a document for owner review in the plain CLI: reproduce it as plain text without
   markdown marks, keep every requirement, tag the items that need his decision ([A], [B]...),
   and end with one recommendation per tag plus the expected answer format ("A ok, B ok").
10. Before offering an option, verify every fact it rests on in the code or on the host (where the data
   lives, what a setting really does); a plausible but wrong option sends his terse answer the wrong way.
   "explain a more" / "explain more": open with a correction of anything said wrong earlier, then explain
   what the thing is for, why it fails (mechanism in one or two sentences), and each option by what changes
   for visitors and for him, with its cost, one recommendation and the answer format.
