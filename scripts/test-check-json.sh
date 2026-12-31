#!/usr/bin/env bash
# shellcheck disable=SC2016 # text for another shell
# Tests check-json.sh with files in a temporary folder, and checks every example in docs/ that
# shows one of these files. Needs jq.
set -euo pipefail

# Without CHECK_BASH, test with the first bash in PATH and with the system's own, which is 3.2 on macOS.
if [ -z "${CHECK_BASH:-}" ]; then
  for b in "$(command -v bash)" /bin/bash; do
    echo "== script run by $b ($("$b" -c 'echo "$BASH_VERSION"'))"
    CHECK_BASH=$b "$b" "$0"
    [ "$b" != /bin/bash ] || break
  done
  exit 0
fi

here=$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)
docs=$here/../docs
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/machines"
fails=0

ok() { if "${@:2}"; then echo "ok    $1"; else echo "FAIL  $1"; fails=$((fails + 1)); fi; }
check() { "$CHECK_BASH" "$here/check-json.sh" "$@" > "$tmp/out" 2> "$tmp/err"; }
says() { check "$tmp/$1" && [ "$(cat "$tmp/out")" = "$tmp/$1: $2" ]; }
# example DOCUMENT NUMBER: the block of JSON with this number in the document.
example() {
  awk -v n="$2" '/^ *```json$/ { inside = ++i == n; next } /^ *```$/ { inside = 0 } inside' "$docs/$1"
}
# change FILE FILTER: the file after a jq filter, written over it. The good one is kept in good/.
change() { jq -c "$2" "$tmp/good/$1" > "$tmp/$1"; }
# refused FILE FILTER WORDS: after this change the check fails with these words.
refused() { change "$1" "$2" && ! check "$tmp/$1" && grep -qF -- "$3" "$tmp/err"; }
passes() { change "$1" "$2" && check "$tmp/$1"; }

echo '-- the examples in the documents'
while read -r document number file; do
  for language in '' .ko; do
    example "$document$language.md" "$number" > "$tmp/$file"
    ok "$document$language.md: $file" check "$tmp/$file"
    cat "$tmp/err"
  done
done <<'LIST'
workflow 1 job.json
review 1 review-2-request.json
review 2 review-2.json
verification 1 report.json
experiment 1 machines/lab-1.json
experiment 2 run.json
guards 1 allowed.jsonl
secrets 1 secrets.jsonl
LIST
ok 'pending.jsonl in docs' check "$docs/pending.jsonl"
if [ -e "$docs/lessons.jsonl" ]; then ok 'lessons.jsonl in docs' check "$docs/lessons.jsonl"; fi
ok 'no other example is left out' [ "$(cat "$docs"/*.md | grep -c '^ *```json$')" -eq 16 ]
mkdir "$tmp/good"
cp -R "$tmp"/*.json* "$tmp/machines" "$tmp/good"

echo '-- the report'
ok 'with something not checked' says report.json 'partly not checked'
change report.json '.criteria[1].result = "pass"'
ok 'with everything passed' says report.json pass
change report.json '.criteria[0].result = "fail"'
ok 'with a failure, also when something else was not checked' says report.json fail
change report.json '.criteria[1].result = "pass" | .review = {result: "not checked", rounds: 0, note: "no reviewer"}'
ok 'without the review' says report.json 'partly not checked'
change report.json '.criteria[1].result = "pass" | .review = {result: "blocked", rounds: 3, note: "one left"}'
ok 'with a review that blocks' says report.json fail
change report.json '.criteria[1].result = "pass" | .review = {result: "skipped", rounds: 0, note: "low risk"}'
ok 'with a review that was skipped' says report.json pass
ok 'a pass without evidence' refused report.json '.criteria[0].evidence = " "' 'criterion 1: pass without evidence'
ok 'not checked without a reason' refused report.json '.criteria[1].evidence = ""' 'criterion 2: evidence does not say why'
ok 'another result' refused report.json '.criteria[0].result = "ok"' 'result is not pass, fail or not checked'
ok 'no criteria' refused report.json '.criteria = []' 'criteria is empty'
ok 'criteria that are no list' refused report.json '.criteria = "all"' 'criterion: not a list'
ok 'a criterion that is a text' refused report.json '.criteria = ["works"]' 'criterion 1: not an object'
ok 'a skipped review without a reason' refused report.json '.review = {result: "skipped", rounds: 0, note: ""}' 'skipped without a reason'
ok 'a passed review without a round' refused report.json '.review.rounds = 0' 'pass without a round'
ok 'a result written by hand' refused report.json '.result = "pass"' 'result is not a field'
ok 'a round that is no whole number' refused report.json '.review.rounds = 1.5' 'rounds is not a number'
ok 'a missing field' refused report.json 'del(.look_at)' 'look_at is missing'

echo '-- the review'
ok 'a pass with a blocking finding' refused review-2.json '.verdict = "pass"' 'pass with a blocking finding'
ok 'a block without one' refused review-2.json 'del(.findings[0])' 'blocked without a blocking finding'
ok 'a pass with a small finding' passes review-2.json '.verdict = "pass" | del(.findings[0])'
ok 'a level that does not exist' refused review-2.json '.findings[1].level = "minor"' 'finding 2: level is not'
ok 'a finding without evidence' refused review-2.json '.findings[0].evidence = ""' 'finding 1: evidence is empty'
ok 'a blocking finding without a fix' refused review-2.json '.findings[0].fix = ""' 'finding 1: fix is empty'
ok 'a problem from before that is no text' refused review-2.json '.before_the_job = [3]' 'before_the_job is not a list of texts'
ok 'a review that checked nothing' refused review-2.json '.checked = []' 'checked needs at least one text'
ok 'no review, with what is missing' passes review-2.json '{verdict: "no review", missing: ["result"]}'
ok 'no review, without it' refused review-2.json '{verdict: "no review", missing: []}' 'missing names nothing'

echo '-- the request'
cp "$tmp/good/review-2-request.json" "$tmp/good/review-1-request.json"
ok 'of the first round' passes review-1-request.json '.round = 1 | del(.changed_since, .earlier_findings, .answers)'
ok 'of the first round with earlier findings' refused review-1-request.json '.round = 1' 'the first round has no earlier findings'
ok 'of a later round without them' refused review-2-request.json 'del(.changed_since, .earlier_findings, .answers)' 'changed_since is missing'
ok 'without the words of the user' refused review-2-request.json 'del(.request)' 'request is missing'
ok 'without done criteria' refused review-2-request.json '.done_criteria = []' 'done_criteria needs'
ok 'without a result' refused review-2-request.json '.result = {}' 'result needs'
ok 'without the commit' refused review-2-request.json 'del(.result.commit)' 'result needs'
ok 'with files instead' passes review-2-request.json '.result = {files: ["a.md"]}'
ok 'with another round than its name' refused review-2-request.json '.round = 3' 'not the number in the name'
ok 'with something settled nowhere' refused review-2-request.json '.settled[0].decided_in = ""' 'settled 1: a field is empty'
ok 'with an answer without evidence' refused review-2-request.json '.answers[0].evidence = ""' 'answer 1: evidence is empty'
ok 'with a claim instead of output' refused review-2-request.json '.already_run = ["tests pass"]' 'already_run 1: not an object'
ok 'with a finding that has no answer' refused review-2-request.json '.answers = []' 'every earlier finding needs one answer'
ok 'with an answer to no finding' refused review-2-request.json '.answers[0].finding = 7 | .answers[0].answer = "left"' 'every earlier finding needs one answer'
ok 'with a blocking finding that was left' refused review-2-request.json '.answers[0].answer = "left"' 'finding 1 blocks and cannot be left'
ok 'with a small finding that was left' passes review-2-request.json '.earlier_findings[0].level = "low" | .answers[0].answer = "left"'

echo '-- the other files'
ok 'a job without done criteria' refused job.json '.fields.done_criteria = []' 'done_criteria needs at least one text'
ok 'a job without a risk' refused job.json '.fields.risk = "high"' 'risk: not an object'
ok 'a job with another risk' refused job.json '.fields.risk.level = "yellow"' 'level is not low, normal or high'
ok 'a job with a list that holds no text' refused job.json '.left = [""]' 'left is not a list of texts'
ok 'a run with an empty field' refused run.json '.data = ""' 'data is empty'
ok 'a run that ended without a result' refused run.json '.result = {}' 'result is empty'
ok 'a run with a result' passes run.json '.result = "12 % faster"'
ok 'a machine under another name' refused machines/lab-1.json '.machine = "lab-2"' 'not the name of the file'
ok 'a machine without a date' refused machines/lab-1.json '.checked = "today"' 'checked is not a date'
ok 'a permission without a date' refused allowed.jsonl '.date = ""' 'line 1: date is not a date'
ok 'a day that does not exist' refused allowed.jsonl '.date = "2026-99-99"' 'line 1: date is not a date'
ok 'another permission' refused allowed.jsonl '.answer = "anything"' 'line 1: answer is not'
ok 'that a machine is no company machine' passes allowed.jsonl '.answer = "not a company machine"'
ok 'a permission without a source' refused allowed.jsonl '.source = ""' 'line 1: source is empty'
ok 'a name with a value behind it' refused secrets.jsonl '.names = ["HF_TOKEN=abc"]' 'line 1: names is not a list of names'
ok 'a name in small letters' refused secrets.jsonl '.names = ["hf_token"]' 'names of variables in capitals'
ok 'a tool that is logged in' passes secrets.jsonl '.names = [] | .how = "logged in"'
ok 'a name without a use yet' passes secrets.jsonl '.task = "" | .how = ""'
ok 'a name without limits' refused secrets.jsonl '.limits = ""' 'limits is empty'
ok 'a task without a name' refused secrets.jsonl '.names = []' 'names is empty'

echo '{"since": "2026-12-31", "what": "a", "times": 2, "proposal": "b"}' > "$tmp/good/lessons.jsonl"
echo '{"since": "2026-12-31", "what": "a", "options": "b", "recommended": "", "ask_again": "c"}' > "$tmp/good/pending.jsonl"
ok 'a lesson' passes lessons.jsonl .
ok 'a lesson without a date' refused lessons.jsonl '.since = "today"' 'since is not a date'
ok 'a lesson without a number' refused lessons.jsonl '.times = "two"' 'times is not a number'
ok 'a lesson with half a time' refused lessons.jsonl '.times = 1.5' 'times is not a number'
ok 'a lesson without a proposal' refused lessons.jsonl '.proposal = ""' 'a field is empty'
ok 'something put off' passes pending.jsonl .
ok 'something put off without a date' refused pending.jsonl '.since = 2026' 'since is not a date'
ok 'something put off without a time to ask' refused pending.jsonl '.ask_again = ""' 'a field is empty'
ok 'a recommendation that is no text' refused pending.jsonl '.recommended = null' 'recommended is not a text'

echo '-- one wrong field after the other'
while IFS='|' read -r file filter words; do
  ok "$file: $words" refused "$file" "$filter" "$words"
done <<'LIST'
job.json|.job = ""|job: job is empty
job.json|.updated = ""|updated is empty
job.json|.fields.goal = ""|goal is empty
job.json|.fields.do_not = "nothing"|do_not is not a list of texts
job.json|.fields.risk.why = ""|why is empty
review-1-request.json|.round = 0|round is not a number from 1
review-2-request.json|.request = ""|request is empty
review-2-request.json|.limits = [3]|limits is not a list of texts
review-2-request.json|.already_run[0].output = ""|already_run 1: a field is empty
review-2-request.json|.checks[0].expect = ""|checks 1: a field is empty
review-2-request.json|.answers[0].answer = "done"|answer is not fixed, not right or left
review-2.json|.verdict = "ok"|verdict is not pass, blocked or no review
report.json|.job = ""|report: job is empty
report.json|.target = ""|target is empty
report.json|.criteria[0].criterion = ""|criterion is empty
report.json|.criteria[0].method = ""|method is empty
report.json|.review.result = "ok"|review: result is not
report.json|.review.note = 3|note is not a text
report.json|.look_at = "nothing"|look_at is not a list of texts
secrets.jsonl|.task = 3|task is not a text
secrets.jsonl|.how = 3|how is not a text
secrets.jsonl|.how = ""|how is empty
LIST

echo '-- the report next to the file of its job'
mkdir -p "$tmp/job/out"
cp "$tmp/good/report.json" "$tmp/job/out/"
# beside FILTER: writes the job's file after this change.
beside() { jq "$1" "$tmp/good/job.json" > "$tmp/job/job.json"; }
left_out() { ! check "$tmp/job/out/report.json" && grep -qF -- "$1" "$tmp/err"; }
beside '.fields.done_criteria = ["It works on Linux too"]'
ok 'with every done criterion' check "$tmp/job/out/report.json"
beside '.fields.done_criteria = ["It works on Linux too", "It is fast"]'
ok 'with one left out' left_out 'job.json is missing: It is fast'
beside '.job = "1228-other"'
ok 'of another job' left_out 'not the one in job.json'
echo '{' > "$tmp/job/job.json"
ok 'with a broken file of the job' left_out 'cannot be compared with job.json'

echo '-- files that cannot be read'
printf '{"since": "2026-12-31", "what": "a", "times": 2, "proposal": "b"}\n{"since": \n' > "$tmp/lessons.jsonl"
ok 'a broken line, with its number' eval '! check "$tmp/lessons.jsonl" && grep -qF "line 2: not JSON" "$tmp/err"'
: > "$tmp/lessons.jsonl"
ok 'an empty list is right' says lessons.jsonl ok
printf '{"job": ' > "$tmp/job.json"
ok 'a broken file' eval '! check "$tmp/job.json" && grep -qF "not JSON" "$tmp/err"'
: > "$tmp/job.json"
ok 'an empty file' eval '! check "$tmp/job.json" && grep -qF "not one JSON value" "$tmp/err"'
ok 'a missing file' eval '! check "$tmp/none/report.json" && grep -qF "cannot be read" "$tmp/err"'
ok 'a name without a check' eval '! check "$tmp/other.json" && grep -qF "no check for a file of this name" "$tmp/err"'
change report.json .
ok 'one bad file among good ones' eval '! check "$tmp/report.json" "$tmp/job.json" && grep -qF "partly not checked" "$tmp/out"'
cp "$tmp/good/machines/lab-1.json" "$tmp/machines/"
ok 'a machine named from inside its folder' eval '(cd "$tmp/machines" && check lab-1.json)'
ok 'an unknown option' eval '! check --nonsense && grep -qF Usage "$tmp/err"'
ok 'no file' eval '! check && grep -qF Usage "$tmp/err"'

if [ "$fails" != 0 ]; then echo "$fails failed"; exit 1; fi
echo 'all passed'
