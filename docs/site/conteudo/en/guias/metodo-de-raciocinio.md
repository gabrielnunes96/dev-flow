---
titulo: Reasoning method
descricao: The sequence of questions that implementing, reviewing, testing and debugging follow in dev-flow.
secao: Guides
ordem: 9
tipo: guia
---
Implementing, reviewing, testing and debugging follow the same method, written in [raciocinio.md](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/raciocinio.md) (in Portuguese). Quality does not depend on the model remembering to think about it.

- **Model before touching.** Input, transformation and output in one sentence. Where there is state and who else writes to it. Where the trust boundaries are.
- **Each unit's contract.** Precondition, postcondition, invariant and what happens on error. What you cannot write down is a missing criterion.
- **Edge cases.** Cardinality (none, one, many, the maximum plus one), absence, numbers, text, time and time zone, order, concurrency, partial failure, dependency down, permission and volume.
- **Cost.** The complexity of the main path. One trip to the database or the network costs more than thousands of in-memory operations. Queries inside loops and everything in memory are the usual suspects. Optimize only with a number in hand.
- **Simulated execution.** Happy path, one edge case and one error, walked through with the values. A difference from what was expected is a bug caught before it exists.
- **Debug by hypotheses.** Reproduce, observe the literal symptom, list hypotheses, rule out the cheapest first, find the root cause and prove it with a test.
- **Decide between alternatives.** At least two real options, with criterion and reason. When in doubt, the simplest and the easiest to revert.
- **No overengineering.** The least code that meets the criteria, in the project's pattern. Quick test: if I delete this, which criterion fails? See [Simplicity](../principios/simplicidade.md).

## Before saying “done”

1. Each criterion has a test that would fail if the criterion broke.
2. Build, lint and tests green in *this* run.
3. Validation in the environment done, or recorded as pending with the reason.
4. What was not verified is said out loud.
