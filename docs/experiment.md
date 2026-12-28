---
name: experiment
description: How to run a test or an experiment on a machine, from the check before the start to what is kept after it. Read it before starting a run
status: draft
---

# Running an experiment

[한국어](experiment.ko.md)

This decides how an agent uses a machine for a run that takes time or resources: a benchmark, a training run, a load test, a
long test. The ordinary tests of a code change follow [verification](verification.md) alone. Which machines there are is in
[personal/environment.md](../personal/environment.md).

## 1. Before the start

- Write down what the run should show, what it is compared with, what counts as success, and the time limit. How to compare
  is chosen from [verification-methods](verification-methods.md).
- If the run needs `sudo`, settle that now, as [guards](guards.md) section 2 says.
- See who uses the GPU, the memory and the disk. If there is not enough room, or someone else's run would be disturbed, do
  not start; tell the user.
- Run it once from start to end at a small size. Start the real run only when that worked.

## 2. While it runs

- Start a long run so that it goes on when the connection or the session ends. Keep the process id, the machine and the
  place of the log.
- Save the state in between when losing the run would cost much.
- Look at the first output soon after the start, then from time to time. On an error, a value that makes no sense, or the
  time limit, stop the run and report.
- Do not change the code or the settings of a run that is going on. A change is a new run.

## 3. After it

- Keep what is needed to repeat it: the commit, the settings, the seed, the command, the machine and the versions that
  matter, and the raw output. The report says where they are.
- Report every run that was made, also the failed ones, not only the best.
- Do not delete or overwrite raw output. A new run writes to a new place.
- Stop the processes this job started, remove its temporary files, and put back the system settings it changed.

## Limits

- Looking at a machine once does not reserve it. Someone else can start a run a minute later.
