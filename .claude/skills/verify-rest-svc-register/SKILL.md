---
name: verify-rest-svc-register
description: TLA+ check that concurrent first requests to one RestView with an auto-created service never raise and all share one RestService (RestView.svc registration in pokie/rest/view.py). Use when a change touches RestView.svc, the auto-service key, or how services are registered in the DI_SERVICES MapLoader.
---

# verify-rest-svc-register

## Promise

1. **NoRaise**: concurrent first requests to one view whose service is auto-created (`record_class` set, no `service_name`; auto-generated views included) never raise from `RestView.svc`. A `ValueError` there becomes a 500 through `RestView.exception_handler`. Source: issue #29 ("Two concurrent first requests ... the second `register` then raises ... the request gets a 500"). The fix's comment is at `pokie/rest/view.py:129-130`.
2. **SameService**: every such request ends up with the one registered `RestService`, so all requests to the view share a single service bound to its `record_class`. Source: issue #29, claim 2 of the plan comment, and the comment at `pokie/rest/view.py:115-116` (one service per record class).

## Run

1. `sh verification/rest-svc-register/check.sh`. Expected: exit 0, printing `NoRaise: expected holds, got holds` and `SameService: expected holds, got holds`. It exits 1 if the covered code moved since the sync point, and 69 if TLC could not run (Java 11+ is needed; the TLC jar is downloaded once and checksummed).
2. Single checks, each takes a few seconds:
   - `sh verification/rest-svc-register/run.sh verification/rest-svc-register/RestSvcRegister.tla verification/rest-svc-register/NoRaise.cfg`: expected exit 0 (holds).
   - `sh verification/rest-svc-register/run.sh verification/rest-svc-register/RestSvcRegister.tla verification/rest-svc-register/SameService.cfg`: expected exit 0 (holds).
   `TLA2TOOLS_JAR` overrides the jar path.

## When the code changes

Diff the covered files against the sync-point commit (the first commit holding the pinned blob: `git log --format=%h --find-object=c577ae01604b606e52feb390028a12db48e312d9 -- pokie/rest/view.py | tail -1`), then `git diff <that commit> -- pokie/rest/view.py`. Update each affected action in `RestSvcRegister.tla` from the code, then update the blob id and identifier lists in `check.sh` and rerun. Replay any new violation against the real code before believing it: drive `RestView.svc` with a service manager whose `contains()` lets another registration in, as `tests/rest/test_issue29_svc_register_race.py` does. Never weaken a property, a bound or the model to make a check pass.

## Model map

| Action | Code (file:line) | Atomic unit | Guarded state |
|---|---|---|---|
| Contains | `pokie/rest/view.py:122`; rick `base/maploader.py:72-78` | one dict-membership check (`name in self._map.keys()`), no lock | `svc_name` entry in `MapLoader._map` |
| Build | `pokie/rest/view.py:126-127` | local object creation | none (local) |
| Register | `pokie/rest/view.py:131-133`; rick `base/maploader.py:137-144` | one critical section under `MapLoader._lock`: raise `ValueError` if the name exists, else set `_map` and `_loaded` | `svc_name` entry in `_map`/`_loaded` |
| Get | `pokie/rest/view.py:123`, `pokie/rest/view.py:134`; rick `base/maploader.py:86-94` | under `_lock`: return `_loaded[name]`, or raise `ValueError` if the name is absent | `svc_name` entry in `_loaded` |

## Bounds and assumptions

- Three concurrent requests, one view, one key. Requests that lose the race behave identically, and different keys share no state on this path apart from the lock.
- rick 0.8.7 `MapLoader` (unchanged since 0.8.5; re-read on the 0.8.7 bump) (DI_SERVICES is a plain `MapLoader`, built in `pokie/core/application.py`). The rick source lives in the installed package, not in this repository, so `check.sh` cannot detect a rick upgrade. Re-read `maploader.py` when bumping rick.
- `MapLoader.register` writes `_map` before `_loaded` (maploader.py:143-144) while `contains` reads `_map` without the lock, so a request can see the name before `_loaded` holds it. The model merges the two into one `registered` only because `get` takes the same `_lock` (maploader.py:89) and so waits for `register` to finish. A rick change that moves either write or `get`'s lookup outside the lock invalidates the model.
- Nothing calls `MapLoader.remove` or `clear_loaded` on DI_SERVICES while serving (no caller in pokie, pokie_test or rick), so `_map` and `_loaded` change together.
- CPython with the GIL: the unlocked dict-membership check in `contains` is atomic.
- One process: each worker process has its own MapLoader, so the promise is per process.

## Not covered

- The explicit `service_name` path (`pokie/rest/view.py:137-140`), which does not register anything.
- Application code that calls `remove`/`clear_loaded` on DI_SERVICES at runtime. `clear_loaded` would make `get` rebuild a `RestService` with no record class.
- Free-threaded Python (no GIL).
- A new writer in a file git does not track is not covered.

## Coverage

- Files: `pokie/rest/view.py` (`RestView.svc`).
- Sync point: `pokie/rest/view.py` at blob `c577ae0` (the commit that binds `RestView.put` records without their primary key; `RestView.svc` is unchanged since the commit that closes #29, only moved down 2 lines, by `RestView.method_fallbacks` and an import); `check.sh` pins the full blob id

## Changing the promise on purpose

Cite the evidence (an issue, a changelog entry or a maintainer's decision), record the old and new wording of the promise here, update the properties and `check.sh`, and rerun.
