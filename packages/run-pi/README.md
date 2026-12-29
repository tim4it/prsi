# run-pi

Runs one Pi coding agent session from Python. Linux and macOS; needs `pi` on the PATH.

```python
from run_pi import run_pi

result = await run_pi("Implement part 1 of PLAN.md", repo="/path/to/worktree")
if result.ok:
    print(result.text, result.output_tokens)
else:
    print("failed:", result.reason)
```

`ok` means Pi finished normally. It does not mean the code works, so run your tests afterwards.

Pi runs commands without asking. Run it in a container for unattended work.

Tests: `python -m unittest discover tests`

License: Apache-2.0
