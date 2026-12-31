---
name: experiment
description: How to run a test. The difference between verification tests and evaluation tests (benchmarks, training runs and the like), and what to do from the check before the start to what is kept after it. Read it before every run of a test
status: agreed
covers:
  - scripts/collect-env.sh
  - scripts/check-json.sh
---

# Running a test

[한국어](experiment.ko.md)

There are two kinds of test, by purpose. When in doubt, it is an evaluation test.

- **Verification test:** shows whether the code is written right. The result should be the same on every machine. Unit tests
  and integration tests are of this kind. Just run it, without the run's folder of section 1.
- **Evaluation test:** shows whether something works as expected in the real environment, and how well. The result depends on
  the machine, settings, data and load. Checking behaviour on the real hardware, long stability runs, benchmarks, load tests,
  training runs and comparisons of scores are of this kind. Everything in this document applies.

A verification test affects the machine or other people when at least one of these is true. Then sections 2 to 4 apply to it
too, except for what concerns the run's folder, `run.json` and `env.txt`:

- It is expected to take more than ten minutes, or that cannot be told.
- It uses a GPU, or most of the machine's memory, disk or processor.
- It runs on a shared machine, or on another machine than the one the agent works on.
- It needs root access, or changes a system setting.

## 1. Where it is written down

What concerns machines and runs is kept in `~/chief` on the machine the agent works on, not in this repository, because
addresses and ways in must not become public. No passwords, keys or tokens there either.

```text
~/chief/
├── machines/<machine>.json     the machine as it is now; rewritten when it changes
└── jobs/<job>/runs/<run>/      one run, named by date and a short name; not changed after the end
    ├── run.json                what the table below asks for
    ├── env.txt                 hardware, software and settings, taken by a script at the start
    ├── scripts/                the scripts and settings files really used, and a patch of uncommitted changes
    └── output/                 raw output
```

- **`machines/<machine>.json`:** address, way in (ssh alias, account, servers in between), hardware, software that is always
  there, the usual system settings, where the data is, lock rules, and the date it was checked. If the file is missing, make
  it, and ask the user for a way in you do not know. That a machine is listed is no permission to connect
  ([guards](guards.md) section 2).
- **`env.txt`:** taken with `scripts/collect-env.sh` on the machine that does the run. The top of the script says how to do
  that for another machine. If the run is inside a container, take it inside the container too. Where it differs from the
  machine's file, correct that file.
- For data or output too large to move, write down where it is and its checksum.

**A machine's file.** What goes into `hardware`, `software` and `settings` depends on the machine; what is not known yet stays
empty.

```json
{
  "machine": "lab-1",
  "address": "lab-1.example.com",
  "ways_in": ["ssh lab-1, through gate.example.com"],
  "hardware": {"cpu": "2 x 32 cores", "gpu": "4 x 48 GB", "memory": "512 GB"},
  "software": {"os": "Ubuntu 26.04"},
  "settings": {"cpu_mode": "performance"},
  "data": ["/data/models"],
  "locks": "/var/lock/gpu.lock, taken before any work",
  "checked": "2026-12-28"
}
```

**What `run.json` says.** All nine fields are there; what each holds may be a text, a list or an object. When one does not
apply, it is `"none"`. `result` is `null` until the run ended.

```json
{
  "purpose": {
    "question": "Is the new cache faster?", "compared_with": "commit 57d24ba", "success": "at least 10 % more requests/s",
    "time_limit": "2 h"
  },
  "code": {"repository": "my-app", "commit": "de52dd7", "patch": "none", "build": "make release"},
  "dependencies": "go.sum at that commit",
  "data": {"path": "/data/requests-10k.json", "sha256": "9f2c…"},
  "machines": [{"machine": "lab-1", "cores": 16}],
  "settings": "none",
  "run": {
    "commands": ["./bench --requests 10000 --seed 1"], "repetitions": 10, "warm_up": "1 run",
    "caches": "cleared", "also_running": "nothing"
  },
  "result": null,
  "run_again": {"commands": ["bash scripts/run.sh"], "same_when": "within 3 %"}
}
```

| Field | What to write |
|---|---|
| `purpose` | What the run should show, the behaviour or numbers expected, what it is compared with, what counts as success, the time limit |
| `code` | Repository, commit, a patch of uncommitted changes, build command and options |
| `dependencies` | The lock file or list of packages, the digest of the container image |
| `data` | Data and models: where they are, version, checksum, preparation |
| `machines` | The name; with several, the role of each and how they are connected. Cores, GPUs and memory given to the run |
| `settings` | System settings changed from the usual, with the old values. Environment variables that matter to the run; of a secret, only the name |
| `run` | The exact commands in order, seed, repetitions, warm-up, whether caches were cleared, what else was running |
| `result` | Whether it worked as expected and what shows it, the numbers and their spread, the command that takes these from the raw output, start and end time, failed runs |
| `run_again` | The commands from preparation to result, and the range that counts as the same result |

It is enough when another agent without the context can run it again from this folder and the machine's file, without asking.
When a result is published or an important decision rests on it, really run it again that way once.

## 2. Before the start

- Read the machine's file, make the run's folder and take `env.txt`.
- Fill in every field of `run.json` that can be known before the start. Settle how to compare from the purpose of the
  test, and write it down too. Do not change the purpose after seeing the result.
- Use `sudo` without asking unless the user said no. The details are in section 2 of [guards](guards.md).
- See who uses the GPU, memory and disk. If there is not enough room, or someone else's run would be disturbed, do not start;
  tell the user.
- On a shared machine, judge by use: someone's processes alone do not mean a test is running, and an idle GPU usually
  means none is. A lock or a notice left there counts even when everything is idle.
- Where lock files are used, take the lock before any work, also a build. Create it in a way that fails when it exists, and
  never overwrite one. If it is taken, wait or tell the user.
- Of the tests that follow this section, run only one at a time on a machine. If one of another job or session is running,
  wait until it ends. Together they share processor, GPU and memory, and change each other's results.
- Run it once from start to end at a small size. Start the real run only when that worked.

## 3. While it runs

- Start a long run so that it goes on when the connection or the session ends, and cleans up after itself, also when it fails:
  its processes, its locks, the memory it reserved.
- Write its process id, the machine and the place of the log into the job's file (`job.json`), so that another session can find
  the run. Check by that id whether it still runs, not by the name of the process.
- Save the state in between when losing the run would cost much.
- Look at the first output soon after the start, then from time to time. On an error, a value that makes no sense, or the
  time limit, stop the run and report.
- Do not change the code or the settings of a run that is going on. A change is a new run, with a new folder.

## 4. After it

- Fill in the rest of `run.json`. The report gives the path of the run's folder.
- Report every run that was made, also the failed ones, not only the best.
- Do not delete or overwrite raw output. A new run writes to a new place.
- Stop this job's processes, remove its temporary files, put back the system settings it changed, and release its locks last.

## Limits

- Looking at a machine once does not reserve it. Someone else can start a run a minute later.
- Even with everything written down, the numbers do not come out identical: parallel work, shared machines and outside
  services differ each time.
- A lock works only when everyone on the machine uses it.
