#!/usr/bin/env bash
# shellcheck disable=SC2016 # in single quotes, $ belongs to jq
# Checks the JSON files that agents keep and hand to each other: whether the fields the documents
# ask for are there, and whether nothing is called a pass without evidence. It only reads. Needs
# jq. Linux and macOS.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: check-json.sh FILE...

The name of a file says what is checked:

  job.json                 the job's file         docs/workflow.md, section 2
  review-<N>-request.json  what the reviewer gets docs/review.md, section 2
  review-<N>.json          the reviewer's answer  docs/review.md, section 5
  report.json              the report of a job    docs/verification.md, section 6
  run.json                 an evaluation test     docs/experiment.md, section 1
  machines/<machine>.json  a machine              docs/experiment.md, section 1
  allowed.jsonl            what the user allowed  docs/guards.md, section 2
  secrets.jsonl            names of secrets       docs/secrets.md, section 2
  lessons.jsonl            repeated mistakes      docs/workflow.md, section 6
  pending.jsonl            what is put off        docs/workflow.md, section 6

Prints one line for each file, for report.json with the result as a whole. When something is
wrong it says what, and exits with 1.
USAGE
}

# Each check is a jq filter that gives one text for every mistake. `lines` runs over a .jsonl file.
common='
  def text: type == "string" and test("[^[:space:]]");
  def texts: type == "array" and all(.[]; text);
  def date: type == "string" and test("^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$");
  def need($ok; $message): if $ok then empty else $message end;
  # Exactly these fields, those in $optional may be missing. Other checks run only when this holds.
  def fields($names; $optional; $where; checks):
    if type != "object" then "\($where): not an object"
    else [ ($names - keys)[] | "\($where): \(.) is missing" ]
       + [ (keys - $names - $optional)[] | "\($where): \(.) is not a field" ]
       | if length > 0 then .[] else empty end
    end,
    (if type == "object" and ($names - keys) == [] then checks else empty end);
  # The same for every item of a list.
  def items($names; $where; checks):
    if type != "array" then "\($where): not a list"
    else to_entries[] | "\($where) \(.key + 1)" as $here | .value
      | fields($names; []; $here; checks | "\($here): \(.)")
    end;
'

job='
  fields(["job", "updated", "fields", "decided", "finished", "left", "waiting_for", "notes"]; []; "job";
    need(.job | text; "job: job is empty"),
    need(.updated | text; "job: updated is empty"),
    (["decided", "finished", "left", "waiting_for", "notes"][] as $f
      | need(.[$f] | texts; "job: \($f) is not a list of texts")),
    (.fields | fields(["target", "goal", "done_criteria", "risk", "do_not", "exit", "allowed"]; []; "fields";
      (["target", "goal", "exit"][] as $f | need(.[$f] | text; "fields: \($f) is empty")),
      need(.done_criteria | texts and length > 0; "fields: done_criteria needs at least one text"),
      (["do_not", "allowed"][] as $f | need(.[$f] | texts; "fields: \($f) is not a list of texts")),
      (.risk | fields(["level", "why"]; []; "risk";
        need(.level | IN("low", "normal", "high"); "risk: level is not low, normal or high"),
        need(.why | text; "risk: why is empty"))))))
'

levels='def level: IN("critical", "high", "medium", "low"); def blocks: IN("critical", "high");
  def findings: items(["level", "where", "problem", "evidence", "fix"]; "finding";
    need(.level | level; "level is not critical, high, medium or low"),
    (["where", "problem", "evidence"][] as $f | need(.[$f] | text; "\($f) is empty")),
    need((.fix | text) or ((.level | blocks | not) and .fix == ""); "fix is empty"));'

request=$levels'
  fields(["round", "request", "done_criteria", "do_not", "settled", "result", "already_run", "checks", "limits"];
    ["changed_since", "earlier_findings", "answers"]; "request";
    need(.round | type == "number" and . >= 1 and . == floor; "request: round is not a number from 1"),
    need(.request | text; "request: request is empty"),
    need(.done_criteria | texts and length > 0; "request: done_criteria needs at least one text"),
    (["do_not", "limits"][] as $f | need(.[$f] | texts; "request: \($f) is not a list of texts")),
    (.settled | items(["what", "decided_in"]; "settled"; need((.what | text) and (.decided_in | text); "a field is empty"))),
    need(.result | type == "object" and (keys - ["repository", "from", "commit", "diff", "files"] == [])
        and all(.[]; text or (texts and length > 0))
        and ((has("repository") and has("from") and has("commit")) or has("diff") or has("files"));
      "request: result needs repository, from and commit, or diff, or files"),
    need($name == "review-\(.round)-request"; "request: round is not the number in the name of the file"),
    (.already_run | items(["command", "commit", "output"]; "already_run";
      need((.command | text) and (.commit | text) and (.output | text); "a field is empty"))),
    (.checks | items(["command", "expect"]; "checks"; need((.command | text) and (.expect | text); "a field is empty"))),
    (if .round == 1 then need(has("changed_since") or has("earlier_findings") or has("answers") | not;
        "request: the first round has no earlier findings")
     else
       need(.changed_since | text; "request: changed_since is missing"),
       (.earlier_findings | findings),
       (.answers | items(["finding", "answer", "evidence"]; "answer";
         need(.answer | IN("fixed", "not right", "left"); "answer is not fixed, not right or left"),
         need(.evidence | text; "evidence is empty"))),
       (if (.earlier_findings | type) == "array" and (.answers | type) == "array"
           and all((.earlier_findings + .answers)[]; type == "object") then
         (.earlier_findings as $found | .answers as $answers
           | need(([$answers[].finding] | sort) == [range(1; ($found | length) + 1)];
               "request: every earlier finding needs one answer, by its number from 1"),
             ($answers[] | select(.answer == "left") | .finding as $n
               | select($n | type == "number") | select($found[$n - 1].level | blocks)
               | "answer: finding \($n) blocks and cannot be left"))
        else empty end)
     end))
'

answer=$levels'
  if type == "object" and .verdict == "no review" then
    fields(["verdict", "missing"]; []; "answer";
      need(.missing | texts and length > 0; "answer: missing names nothing"))
  else
    fields(["verdict", "findings", "before_the_job", "checked"]; []; "answer";
      need(.verdict | IN("pass", "blocked"); "answer: verdict is not pass, blocked or no review"),
      (.findings | findings),
      need(.before_the_job | texts; "answer: before_the_job is not a list of texts"),
      need(.checked | texts and length > 0; "answer: checked needs at least one text"),
      (if (.findings | type) == "array" and all(.findings[]; type == "object") then
        any(.findings[]; .level | blocks) as $blocked
        | need(.verdict != "pass" or ($blocked | not); "answer: pass with a blocking finding"),
          need(.verdict != "blocked" or $blocked; "answer: blocked without a blocking finding")
       else empty end))
  end
'

report='
  fields(["job", "target", "criteria", "review", "not_checked", "look_at"]; []; "report";
    need(.job | text; "report: job is empty"),
    need(.target | text; "report: target is empty"),
    need(.criteria | type == "array" and length > 0; "report: criteria is empty"),
    (.criteria | items(["criterion", "method", "result", "evidence"]; "criterion";
      need(.criterion | text; "criterion is empty"),
      need(.method | text; "method is empty"),
      need(.result | IN("pass", "fail", "not checked"); "result is not pass, fail or not checked"),
      need(.evidence | text;
        if .result == "not checked" then "evidence does not say why it was not checked"
        else "\(.result) without evidence" end))),
    (.review | fields(["result", "rounds", "note"]; []; "review";
      need(.result | IN("pass", "blocked", "skipped", "not checked"); "review: result is not pass, blocked, skipped or not checked"),
      need(.rounds | type == "number" and . >= 0 and . == floor; "review: rounds is not a number"),
      need((.result | IN("pass", "blocked") | not) or .rounds != 0; "review: \(.result) without a round"),
      need((.result == "pass") or (.note | text); "review: \(.result) without a reason in note"),
      need(.note | type == "string"; "review: note is not a text"))),
    (["not_checked", "look_at"][] as $f | need(.[$f] | texts; "report: \($f) is not a list of texts")))
'
whole='
  [.criteria[].result, .review.result]
  | if any(.[]; IN("fail", "blocked")) then "fail"
    elif any(.[]; . == "not checked") then "partly not checked" else "pass" end
'

run='
  def filled: . != null and . != "" and . != [] and . != {};
  fields(["purpose", "code", "dependencies", "data", "machines", "settings", "run", "result", "run_again"]; []; "run";
    (to_entries[] | select(.key != "result") | need(.value | filled; "run: \(.key) is empty; write \"none\" when it does not apply")),
    need(.result == null or (.result | filled); "run: result is empty; it is null until the run ended"))
'

machine='
  fields(["machine", "address", "ways_in", "hardware", "software", "settings", "data", "locks", "checked"]; []; "machine";
    need(.machine == $name; "machine: machine is not the name of the file"),
    need(.checked | date; "machine: checked is not a date such as 2026-12-31"))
'

allowed='
  fields(["date", "machine", "answer", "source"]; []; "allowed";
    need(.date | date; "date is not a date such as 2026-12-31"),
    need(.answer | IN("sudo", "no sudo", "not a company machine");
      "answer is not sudo, no sudo or not a company machine"),
    (["machine", "source"][] as $f | need(.[$f] | text; "\($f) is empty")))
'

secrets='
  fields(["task", "names", "how", "limits"]; []; "secrets";
    need(.task | type == "string"; "task is not a text"),
    need(.names | type == "array" and all(.[]; type == "string" and test("^[A-Z_][A-Z0-9_]*$"));
      "names is not a list of names of variables in capitals"),
    need(.names != [] or .how == "logged in"; "names is empty and how is not \"logged in\""),
    need(.how | type == "string"; "how is not a text"),
    need((.task | text | not) or (.how | text); "how is empty"),
    need(.limits | text; "limits is empty"))
'

lessons='
  fields(["since", "what", "times", "proposal"]; []; "lesson";
    need(.since | date; "since is not a date such as 2026-12-31"),
    need((.what | text) and (.proposal | text); "a field is empty"),
    need(.times | type == "number" and . >= 1 and . == floor; "times is not a number from 1"))
'

pending='
  fields(["since", "what", "options", "recommended", "ask_again"]; []; "pending";
    need(.since | date; "since is not a date such as 2026-12-31"),
    need((.what | text) and (.options | text) and (.ask_again | text); "a field is empty"),
    need(.recommended | type == "string"; "recommended is not a text"))
'

case ${1:-} in
  -h | --help) usage; exit 0 ;;
  '' | -*) usage >&2; exit 1 ;;
esac
command -v jq > /dev/null || { echo 'check-json: jq is not installed' >&2; exit 1; }

bad=0
# Compares a report with the job.json one folder up, if there is one. Fails and says what is wrong.
left_out() {
  local job_file found
  job_file=$(dirname "$1")/../job.json
  [ -f "$job_file" ] || return 0
  found=$(jq -r --slurpfile job "$job_file" '
    if .job != $job[0].job then "report: job is not the one in job.json" else empty end,
    ([.criteria[].criterion] as $has | $job[0].fields.done_criteria[] | select(IN($has[]) | not)
      | "report: a done criterion of job.json is missing: \(.)")' "$1" 2>&1) \
    || found="report: cannot be compared with job.json: $found"
  [ -z "$found" ] || { printf '%s\n' "$found"; return 1; }
}
wrong() { echo "$1: $2" >&2; bad=1; }

for file in "$@"; do
  base=${file##*/} folder=$(basename "$(cd "$(dirname -- "$file")" > /dev/null 2>&1 && pwd)")
  case $base in
    job.json) check=$job ;;
    report.json) check=$report ;;
    run.json) check=$run ;;
    allowed.jsonl) check=$allowed ;;
    secrets.jsonl) check=$secrets ;;
    lessons.jsonl) check=$lessons ;;
    pending.jsonl) check=$pending ;;
    *)
      if [[ $base =~ ^review-[1-9][0-9]*-request\.json$ ]]; then check=$request
      elif [[ $base =~ ^review-[1-9][0-9]*\.json$ ]]; then check=$answer
      elif [ "$folder" = machines ] && [[ $base == *.json ]]; then check=$machine
      else wrong "$file" 'no check for a file of this name'; continue; fi ;;
  esac
  [ -f "$file" ] && [ -r "$file" ] || { wrong "$file" 'cannot be read'; continue; }

  # A .json file holds one value. In a .jsonl file every line holds one, and it may be empty.
  if [[ $base == *.jsonl ]]; then
    filter='split("\n") | to_entries[] | select(.value != "") | "line \(.key + 1)" as $line
      | (.value | try {value: fromjson} catch {broken: true})
      | if .broken then "\($line): not JSON" else .value | ('$check') | "\($line): \(.)" end'
    raw=-R
  else
    filter='if length != 1 then "not one JSON value" else .[0] | ('$check') end'
    raw=
  fi
  if ! mistakes=$(jq -r -s ${raw:+"$raw"} --arg name "${base%.json}" "$common $filter" "$file" 2>&1); then
    wrong "$file" "not JSON: $mistakes"
  elif [ -n "$mistakes" ]; then
    while IFS= read -r line; do wrong "$file" "$line"; done <<< "$mistakes"
  elif [ "$base" = report.json ] && ! missing=$(left_out "$file"); then
    while IFS= read -r line; do wrong "$file" "$line"; done <<< "$missing"
  elif [ "$base" = report.json ]; then
    echo "$file: $(jq -r "$whole" "$file")"
  else
    echo "$file: ok"
  fi
done
exit "$bad"
