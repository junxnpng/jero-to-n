#!/usr/bin/env bash
# Prints the hardware, software and settings of this machine, for the env.txt that
# docs/experiment.md asks for. It only reads. Linux and macOS.
#
# On another machine, without copying anything there:
#   ssh HOST bash -s -- --repo /path/to/code < collect-env.sh > env.txt
#
# Tools and packages are those of the shell that runs it. Turn on the run's own
# environment (venv, conda, modules) first; over ssh, in the same command.
#
# It never prints environment variables or the arguments of processes, which can hold
# secrets, and it hides logins inside URLs. Addresses belong in the machine's own file.
#
# No `set -e`: a missing or failing command is noted in the output, and the rest goes on.
set -u
export LC_ALL=C
PATH=$PATH:/usr/sbin:/sbin:${ROCM_PATH:-/opt/rocm}/bin

usage() {
  cat <<'USAGE'
Usage: collect-env.sh [--repo FOLDER]... > env.txt

  --repo FOLDER  also print the commit and the uncommitted files of this git repository

COLLECT_ENV_SECONDS sets how long one command may take (default: 30).
USAGE
}

# Without Apple's developer tools these are stand-ins that open an install window.
mac_placeholder() {
  case $1 in
    /usr/bin/gcc | /usr/bin/g++ | /usr/bin/clang | /usr/bin/ld | /usr/bin/make | /usr/bin/python3 | /usr/bin/git)
      [ "$(uname -s)" = Darwin ] && ! xcode-select -p > /dev/null 2>&1 ;;
    *) return 1 ;;
  esac
}

have() {
  local path
  path=$(command -v "$1" 2> /dev/null) && ! mac_placeholder "$path"
}

# A command that hangs, such as a GPU tool with a broken driver, must not stop the rest.
# Where there is no `timeout`, as on older macOS, nothing cuts it off.
limited() {
  if have timeout; then timeout -k 5 "${COLLECT_ENV_SECONDS:-30}" "$@"; else "$@"; fi
}

section() { printf '\n## %s\n' "$1"; }

# show COMMAND [ARGUMENT]...: the command line, then its output. Takes programs and the functions below.
show() {
  local status=0
  printf '\n$ %s\n' "$*"
  if ! have "$1"; then echo '(not found)'; return 0; fi
  if [ "$(type -t "$1")" = file ]; then
    limited "$@" < /dev/null 2>&1 || status=$?
  else
    "$@" < /dev/null 2>&1 || status=$?
  fi
  [ "$status" = 0 ] || echo "(exit $status)"
}

# Leaves out the lines with serial numbers and ids of the hardware.
without_ids() { (set -o pipefail; limited "$@" 2>&1 | awk 'tolower($0) !~ /serial|uuid/'); }

file() {
  printf '\n$ cat %s\n' "$1"
  if [ -r "$1" ]; then cat "$1"; else echo '(not found)'; fi
}

busiest_processes() {
  echo '%CPU %MEM USER PID COMMAND'
  ps -Ao pcpu=,pmem=,user=,pid=,comm= | sort -rn | head -n 15
}

tool_versions() {
  local tool
  for tool in gcc g++ clang hipcc ld cmake make ninja rustc cargo python3 node docker podman git; do
    if have "$tool"; then
      printf '%s (%s): ' "$tool" "$(command -v "$tool")"
      limited "$tool" --version 2>&1 | grep -v '^$' | head -n 1
    fi
  done
  # Prints its versions in the last lines.
  if have nvcc; then limited nvcc --version 2>&1 | tail -n 2; fi
  if have go; then printf 'go (%s): ' "$(command -v go)"; limited go version; fi
  if have java; then printf 'java (%s): ' "$(command -v java)"; limited java -version 2>&1 | head -n 1; fi
}

cpu_governors() { cat /sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor | sort | uniq -c; }

network_cards() {
  local card
  for card in /sys/class/net/*; do
    printf '%s state=%s speed=%s mtu=%s driver=%s\n' "${card##*/}" \
      "$(cat "$card/operstate" 2> /dev/null)" "$(cat "$card/speed" 2> /dev/null)" "$(cat "$card/mtu" 2> /dev/null)" \
      "$(basename "$(readlink "$card/device/driver" 2> /dev/null)")"
  done
}

# Root can read net.ipv4.tcp_fastopen_key, which is a secret.
kernel_settings() {
  limited sysctl -a 2> /dev/null | grep -v '_key' | grep -E '^(vm|net\.core|net\.ipv4\.(tcp|udp)|kernel\.(sched|numa|perf|randomize|pid_max|shm|threads))' | sort
}

# Never plain `nvidia-smi` or `amd-smi`: their tables of processes can hold parts of command lines.
nvidia_gpus() {
  show nvidia-smi --query-gpu=index,name,driver_version,vbios_version,memory.total,power.limit,clocks.max.sm,persistence_mode --format=csv
  show nvidia-smi --query-gpu=index,utilization.gpu,memory.used,temperature.gpu --format=csv
  show nvidia-smi --query-compute-apps=gpu_bus_id,pid,used_memory --format=csv
  show nvidia-smi topo -m
}

# rocm-smi is the older tool, for machines that do not have amd-smi yet.
amd_gpus() {
  file "${ROCM_PATH:-/opt/rocm}/.info/version"
  if have amd-smi; then
    show without_ids amd-smi version
    show without_ids amd-smi static
    show without_ids amd-smi metric --usage --power --temperature
    # On their own, because not every platform knows them.
    show without_ids amd-smi metric --mem-usage
    show without_ids amd-smi metric --perf-level
    show without_ids amd-smi topology
  else
    show rocm-smi --showproductname --showdriverversion --showvbios --showmeminfo vram --showmaxpower --showperflevel --showuse --showtemp --showtopo
  fi
}

linux_machine() {
  section Hardware
  show lscpu
  show numactl --hardware
  show free -h
  show lsblk -o NAME,MODEL,SIZE,ROTA,TYPE,FSTYPE,MOUNTPOINT
  show df -hlT
  show network_cards
  nvidia_gpus
  amd_gpus
  section System
  file /etc/os-release
  file /proc/cmdline
  show systemd-detect-virt
  section Settings
  show cpu_governors
  file /sys/devices/system/cpu/intel_pstate/no_turbo
  file /sys/devices/system/cpu/cpufreq/boost
  file /sys/devices/system/cpu/smt/control
  file /sys/kernel/mm/transparent_hugepage/enabled
  show swapon --show
  show kernel_settings
}

mac_machine() {
  section Hardware
  show sysctl hw.model machdep.cpu.brand_string hw.physicalcpu hw.logicalcpu hw.memsize
  show sysctl hw.perflevel0.physicalcpu hw.perflevel1.physicalcpu
  show without_ids system_profiler SPDisplaysDataType
  show df -hl
  section System
  show sw_vers
  section Settings
  show pmset -g
  show sysctl vm.swapusage kern.maxfiles kern.maxproc
}

# A plain `git status` rewrites the index of the repository it looks at.
repository() {
  section "Repository $1"
  show git --no-optional-locks -C "$1" rev-parse HEAD
  show git --no-optional-locks -C "$1" branch --show-current
  show git --no-optional-locks -C "$1" remote -v
  show git --no-optional-locks -C "$1" status --short
  show git --no-optional-locks -C "$1" submodule status --recursive
}

packages() {
  section Packages
  show python3 -m pip freeze
  show conda list
  show dpkg-query -W
  show rpm -qa
  show brew list --versions
}

# Called on the last line, so that `bash -s` has read all of the script before it starts.
main() {
  local repos=() repo
  while [ $# -gt 0 ]; do
    case $1 in
      --repo) [ $# -ge 2 ] || { echo 'collect-env: --repo needs a folder' >&2; return 2; }; repos+=("$2"); shift ;;
      -h | --help) usage; return 0 ;;
      *) usage >&2; echo "collect-env: unknown argument: $1" >&2; return 2 ;;
    esac
    shift
  done

  {
    echo '# Environment'
    show date '+%Y-%m-%d %H:%M:%S %z'
    show uname -a
    case $(uname -s) in
      Linux) linux_machine ;;
      Darwin) mac_machine ;;
      *) echo "(no machine details for $(uname -s))" ;;
    esac
    show ulimit -a
    section 'Load at this moment'
    show uptime
    show busiest_processes
    section Tools
    show tool_versions
    for repo in ${repos[@]+"${repos[@]}"}; do repository "$repo"; done
    packages
  } | sed -E 's#://[^/[:space:]]+@#://***@#g'
}

main "$@"
