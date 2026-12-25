#!/bin/sh
# Staleness guard and model check for verification/rest-svc-register (RestView.svc registration race).
# Exits 1 on a mismatch or stale coverage, 69 when a check could not run, 0 otherwise.
cd "$(git rev-parse --show-toplevel)" || exit 1
SYNC="pokie/rest/view.py blob c577ae0 (the commit that binds RestView.put records without their primary key)"
D=verification/rest-svc-register
status=0

# 1. covered files must be unchanged since the sync point
for pair in "pokie/rest/view.py:c577ae01604b606e52feb390028a12db48e312d9"; do
  f=${pair%%:*}; want=${pair#*:}
  got=$(git hash-object "$f" 2>/dev/null)
  if [ "$got" != "$want" ]; then echo "$f: changed since $SYNC"; exit 1; fi
done

# 2. the set of tracked files naming the guarded state must be unchanged
for pair in "svc_name:pokie/rest/view.py"; do
  id=${pair%%:*}; want=${pair#*:}
  got=$(git grep --no-color -l -F -e "$id" -- . ':(exclude)verification/' ':(exclude).claude/skills/verify-rest-svc-register' | sort | tr '\n' ' ' | sed 's/ $//')
  if [ "$got" != "$want" ]; then echo "$id: files changed since $SYNC"; exit 1; fi
done

# 3. run each check
run() { # cfg expected property
  out=$(sh "$D/run.sh" "$D/RestSvcRegister.tla" "$D/$1.cfg" 2>&1); e=$?
  if [ $e -eq 0 ]; then got=holds
  elif [ $e -ge 11 ] && [ $e -le 14 ] && printf '%s\n' "$out" | grep -q "Invariant $3 is violated"; then got=violated
  elif [ $e -ge 11 ] && [ $e -le 14 ]; then got=mismatch
  else got=not-run; fi
  echo "$1: expected $2, got $got"
  if [ "$got" = not-run ]; then [ $status -eq 1 ] || status=69
  elif [ "$got" != "$2" ]; then status=1; fi
}
run NoRaise holds NoRaise
run SameService holds SameService
exit $status
