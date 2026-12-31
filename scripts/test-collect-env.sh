#!/usr/bin/env bash
# Tests collect-env.sh on this machine, and its Linux part with stand-ins for the Linux commands.
# shellcheck disable=SC2016 # text for another shell
set -euo pipefail

# Without COLLECT_BASH, test with the first bash in PATH and with the system's own, which is 3.2 on macOS.
if [ -z "${COLLECT_BASH:-}" ]; then
  for b in "$(command -v bash)" /bin/bash; do
    echo "== collector run by $b ($("$b" -c 'echo "$BASH_VERSION"'))"
    COLLECT_BASH=$b "$b" "$0"
    [ "$b" != /bin/bash ] || break
  done
  exit 0
fi

here=$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)
script=$here/collect-env.sh
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fails=0

ok() { if "${@:2}"; then echo "ok    $1"; else echo "FAIL  $1"; fails=$((fails + 1)); fi; }
not() { ! "$@"; }
has() { grep -qF -- "$2" "$tmp/$1"; }
exits() { local want=$1 got=0; shift; "$@" > "$tmp/out" 2>&1 || got=$?; [ "$got" = "$want" ]; }
collect() { "$COLLECT_BASH" "$script" "$@"; }
stub() { printf '#!/bin/sh\n%s\n' "$2" > "$tmp/bin/$1"; chmod +x "$tmp/bin/$1"; }

repo=$tmp/code
git init -q "$repo"
git -C "$repo" -c user.name=t -c user.email=t@example.com commit -q --allow-empty -m first
git -C "$repo" remote add origin https://someone:url@secret@ghe.example.com/a/b.git
echo one > "$repo/tracked.txt"
git -C "$repo" add tracked.txt
git -C "$repo" -c user.name=t -c user.email=t@example.com commit -q -m second
touch "$repo/not-committed.txt"
# Same content with a new time: a plain `git status` would now rewrite the index.
touch -t 203001010000 "$repo/tracked.txt"

echo '-- this machine'
index_before=$(cksum < "$repo/.git/index")
export COLLECT_TEST_TOKEN=env-secret
ok 'exits 0' exits 0 collect --repo "$repo"
mv "$tmp/out" "$tmp/real"
ok 'leaves the index of the repository alone' [ "$(cksum < "$repo/.git/index")" = "$index_before" ]
for title in Hardware System Settings 'Load at this moment' Tools "Repository $repo" Packages; do
  ok "has the section $title" has real "## $title"
done
ok 'prints the commit' has real "$(git -C "$repo" rev-parse HEAD)"
ok 'prints uncommitted files' has real not-committed.txt
ok 'prints the remote' has real ghe.example.com/a/b.git
ok 'hides a login in a URL' not grep -qE 'someone|url@secret|secret@' "$tmp/real"
ok 'does not list the environment variables' not has real env-secret

echo '-- arguments'
ok 'help exits 0' exits 0 collect --help
ok 'unknown argument exits 2' exits 2 collect --nonsense
ok '--repo without a folder exits 2' exits 2 collect --repo
ok 'a folder that is no repository does not stop it' exits 0 collect --repo "$tmp/missing"
ok 'and the rest still follows' has out '## Packages'

echo '-- Linux, with stand-ins'
mkdir "$tmp/bin"
stub uname 'echo "$SYSTEM"'
export SYSTEM=Linux
stub lscpu 'echo "Model name: Stand-in CPU"'
stub nvidia-smi 'case "$*" in "" | -q* | pmon* | *process_name*) echo gpu-process-secret ;; esac; echo "Stand-in GPU"; exit 9'
stub amd-smi 'case "$*" in "" | list* | monitor* | process*) echo amd-process-secret ;; esac
printf "asked amd-smi %s\nMARKET_NAME: Stand-in AMD\nASIC_SERIAL: serial-secret\nHIP_UUID: uuid-secret\n" "$*"; exit 8'
stub rocm-smi 'case "$*" in "" | *pid* | *serial* | *uniqueid* | *allinfo*) echo rocm-secret ;; esac; echo "asked rocm-smi $*"'
stub hipcc 'echo "HIP version: 99"'
mkdir -p "$tmp/rocm/.info"
echo 99.1.0 > "$tmp/rocm/.info/version"
export ROCM_PATH=$tmp/rocm
stub sysctl 'printf "vm.swappiness = 60\nkernel.hostname = left-out\nnet.ipv4.tcp_fastopen_key = key-secret\nnet.ipv4.tcp_rmem = 4096\nnet.core.rmem_max = 212992\n"'
stub ps 'echo "9 9 someone 1 asked-for $*"'
stub numactl 'echo "numactl read: <$(cat)>"'
PATH=$tmp/bin:$PATH
ok 'exits 0' exits 0 collect
mv "$tmp/out" "$tmp/linux"
ok 'prints the processor' has linux 'Stand-in CPU'
ok 'prints the GPU' has linux 'Stand-in GPU'
ok 'asks the GPU for no process names' not has linux gpu-process-secret
ok 'but for its load' has linux utilization.gpu
ok 'notes a failing command' has linux '(exit 9)'
ok 'prints the AMD GPU' has linux 'Stand-in AMD'
for call in version static 'metric --usage --power --temperature' 'metric --mem-usage' 'metric --perf-level' topology; do
  ok "asks amd-smi for $call" grep -qx "asked amd-smi $call" "$tmp/linux"
done
ok 'and the ROCm version' has linux 99.1.0
ok 'and the HIP version' has linux 'HIP version: 99'
ok 'without serial numbers' not has linux serial-secret
ok 'without hardware ids' not has linux uuid-secret
ok 'asks amd-smi for no process names' not has linux amd-process-secret
ok 'notes that amd-smi failed' has linux '(exit 8)'
ok 'leaves the older tool alone' not has linux 'asked rocm-smi'
ok 'prints kernel settings' has linux 'vm.swappiness = 60'
ok 'and those of the network' has linux 'net.ipv4.tcp_rmem = 4096'
ok 'leaves out other kernel values' not has linux left-out
ok 'leaves out the key among them' not has linux key-secret
ok 'asks for the names of processes, not their arguments' has linux 'asked-for -Ao pcpu=,pmem=,user=,pid=,comm='
ok 'goes on to the end' has linux '## Packages'

rm "$tmp/bin/amd-smi"
if ! command -v amd-smi > /dev/null; then
  ok 'exits 0 without amd-smi' exits 0 collect
  ok 'then asks the older tool' has out 'asked rocm-smi --showproductname'
  ok 'and that for no process names or ids' not has out rocm-secret
fi

if command -v timeout > /dev/null; then
  echo '-- a command that hangs'
  # They end by themselves, in case nothing cuts them off.
  stub lscpu 'trap "" TERM; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do sleep 1; done'
  stub free 'exec sleep 12'
  export COLLECT_ENV_SECONDS=1
  ok 'exits 0' exits 0 collect
  unset COLLECT_ENV_SECONDS
  ok 'is cut off' has out '(exit 124)'
  ok 'is killed when it ignores that' has out '(exit 137)'
  ok 'and the rest still follows' has out '## Packages'
else
  echo '-- a command that hangs: not tested, there is no timeout command here'
fi

echo '-- read from standard input, as over ssh'
stub lscpu 'echo "Model name: Stand-in CPU"'
stub free 'echo free'
{ cat "$script"; echo 'echo after-the-script'; } | "$COLLECT_BASH" -s -- --repo "$repo" > "$tmp/stdin" 2>&1
ok 'a command gets no input' has stdin 'numactl read: <>'
ok 'so it cannot swallow what follows' grep -qx after-the-script "$tmp/stdin"
ok 'takes arguments and goes on to the end' has stdin "## Repository $repo"
ok 'and prints the packages' has stdin '## Packages'

echo '-- macOS, with stand-ins'
export SYSTEM=Darwin
stub system_profiler 'printf "Chipset Model: Stand-in GPU\nDisplay Serial Number: serial-secret\nHardware UUID: uuid-secret\n"'
stub sw_vers 'echo "ProductVersion: 99"'
ok 'exits 0' exits 0 collect
ok 'prints the GPU' has out 'Stand-in GPU'
ok 'prints the version' has out 'ProductVersion: 99'
ok 'prints no serial number' not has out serial-secret
ok 'prints no hardware id' not has out uuid-secret
if [ "$(command -v make)" = /usr/bin/make ]; then
  stub xcode-select 'exit 0'
  ok 'exits 0 with the developer tools' exits 0 collect
  ok 'then names them' has out 'make (/usr/bin/make)'
  stub xcode-select 'exit 2'
  ok 'exits 0 without them' exits 0 collect
  ok 'then starts none of their stand-ins, which open a window' not has out '(/usr/bin/make)'
fi

if [ "$fails" != 0 ]; then echo "$fails failed"; exit 1; fi
echo 'all passed'
