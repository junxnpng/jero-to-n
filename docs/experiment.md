---
name: experiment
description: How to run a test or an experiment on a machine, from the check before the start to what is kept after it. Read it before every run of a test or an experiment
status: draft
---

# Running an experiment

[한국어](experiment.ko.md)

This decides how an agent uses a machine to run a test or an experiment. Which machines there are is in
[personal/environment.md](../personal/environment.md).

Everything below applies when at least one of these is true:

- It measures something: a benchmark, a load test, a training run, a comparison of scores.
- It is expected to take more than ten minutes, or that cannot be told.
- It uses a GPU, or most of the machine's memory, disk or processor.
- It runs on a shared machine, or on another machine than the one the agent works on.
- It needs root access, or changes a system setting.

When none is, it is an ordinary test, and [verification](verification.md) alone is enough.

## 1. Before the start

- Write down what the run should show, what it is compared with, what counts as success, and the time limit. How to compare
  is chosen from [verification-methods](verification-methods.md).
- If the run needs `sudo`, settle that now, as [guards](guards.md) section 2 says.
- See who uses the GPU, the memory and the disk. If there is not enough room, or someone else's run would be disturbed, do
  not start; tell the user.
- On a shared machine, judge by use, not by names. Someone's processes alone do not mean an experiment is running, and an
  idle GPU usually means none is. A lock or a notice left on the machine counts even when everything is idle.
- If the machine is shared through lock files, take the lock before any work there, also before a build. Create it in a way
  that fails when it already exists, and never overwrite one. If it is taken, wait or tell the user.
- Run only one of the runs these rules apply to on a machine at a time, also when they come from different sessions.
- Run it once from start to end at a small size. Start the real run only when that worked.

## 2. While it runs

- Start a long run so that it goes on when the connection or the session ends. Write the process id, the
  machine and the place of the log into the job's file from section 2 of [workflow](workflow.md).
- Make a long run clean up after itself, also when it fails: its processes, its locks, the memory it reserved.
- To see whether a run on another machine is still going, check the process id that was kept. A search by name can find the
  search itself.
- Save the state in between when losing the run would cost much.
- Look at the first output soon after the start, then from time to time. On an error, a value that makes no sense, or the
  time limit, stop the run and report.
- Do not change the code or the settings of a run that is going on. A change is a new run.

## 3. After it

- Keep what is needed to repeat it: the commit, the settings, the seed, the command, the machine and the versions that
  matter, and the raw output. The report says where they are.
- Report every run that was made, also the failed ones, not only the best.
- Do not delete or overwrite raw output. A new run writes to a new place.
- Stop the processes this job started, remove its temporary files, put back the system settings it changed, and release its
  locks last.

## Limits

- Looking at a machine once does not reserve it. Someone else can start a run a minute later.
- A lock works only when everyone on the machine uses it.
