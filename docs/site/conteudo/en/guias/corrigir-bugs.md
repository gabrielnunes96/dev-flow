---
titulo: Fixing bugs
descricao: /fluxo:depurar fixes the root cause — reproduce, investigate by hypotheses, prove with a test and only then fix.
secao: Guides
ordem: 4
tipo: guia
---
Run `/fluxo:depurar` with the error message or a description of the problem. The rule: first a failing test, then the fix.

## The path

1. **Record and reproduce.** The literal symptom goes to `bug.md`, with the smallest command that shows the error. Without reproduction there is no fix, only a guess.
2. **Investigate by hypotheses.** `depurador` lists 2 to 4 hypotheses, tests first the cheapest one to rule out and uses `git bisect` when there is a good version.
3. **Prove.** A regression test that fails for the right reason.
4. **Fix.** The smallest change at the cause, not at the symptom: no `try` that swallows the error, no `if` for the reported case, no `sleep` to hide a race.
5. **Close.** Reviewer, validation in the environment, cleanup of temporary files and a commit with your permission. `bug.md` keeps the cause, the fix and the proof.

If the cause is obvious and local, such as a missing import, step 2 is skipped. The test is not.

> [!WARNING]
> Bug in production with impact? Mitigating comes before fixing: rollback, feature flag or turning the job off. That decision is yours, and the flow warns you before going on.
