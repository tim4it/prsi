Review this branch like a pull request. Do not change any files.

$ticket

The change is `git diff $base_branch...HEAD`. Check that every acceptance criterion is met, then correctness, edge cases, error handling, security, and whether the tests would really catch a mistake.

Severity:
- blocker: wrong result, data loss, security hole, or a criterion that is not met
- major: a real bug or a missing test for important behaviour
- minor: worth mentioning, but fine to merge

Report only problems you can point to in the code. If there are none, return an empty list.
