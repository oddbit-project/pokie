---------------------------- MODULE RestSvcRegister ----------------------------
(* Concurrent first requests to one auto-generated RestView resolving its service through
   RestView.svc (pokie/rest/view.py:108-134) against rick's MapLoader
   (rick/base/maploader.py). One process is one request; each action is one atomic step. *)
EXTENDS Naturals, FiniteSets

CONSTANTS Procs, NONE

VARIABLES
    registered,   \* MapLoader._map/_loaded entry for svc_name: NONE or the service registered.
                  \* Assumes nothing calls MapLoader.remove/clear_loaded on DI_SERVICES while serving
                  \* (no caller in pokie, pokie_test or rick), so _map and _loaded move together.
    pc,           \* per request: "contains", "build", "register", "get", "done", "raised"
    own,          \* per request: the RestService it built (NONE before build)
    result        \* per request: the service it returned (NONE until done)

vars == <<registered, pc, own, result>>

Init ==
    /\ registered = NONE
    /\ pc = [p \in Procs |-> "contains"]
    /\ own = [p \in Procs |-> NONE]
    /\ result = [p \in Procs |-> NONE]

\* view.py:121 `if mgr.contains(svc_name)`; maploader.py:72-78 `name in self._map.keys()`,
\* one dict lookup, no lock. True -> view.py:122 `return mgr.get(svc_name)` (next action).
Contains(p) ==
    /\ pc[p] = "contains"
    /\ pc' = [pc EXCEPT ![p] = IF registered # NONE THEN "get" ELSE "build"]
    /\ UNCHANGED <<registered, own, result>>

\* view.py:125-126 `svc = RestService(self.di); svc.set_record_class(...)`: local only.
Build(p) ==
    /\ pc[p] = "build"
    /\ own' = [own EXCEPT ![p] = p]
    /\ pc' = [pc EXCEPT ![p] = "register"]
    /\ UNCHANGED <<registered, result>>

\* view.py:131 `mgr.register(svc_name, svc)`; maploader.py:137-144, one critical section under
\* self._lock: raises ValueError when the name exists, else sets _map and _loaded.
\* view.py:132 `except ValueError:` sends the loser to view.py:133 `return mgr.get(svc_name)`.
Register(p) ==
    /\ pc[p] = "register"
    /\ IF registered = NONE
          THEN /\ registered' = own[p]
               /\ result' = [result EXCEPT ![p] = own[p]]
               /\ pc' = [pc EXCEPT ![p] = "done"]
          ELSE /\ pc' = [pc EXCEPT ![p] = "get"]
               /\ UNCHANGED <<registered, result>>
    /\ UNCHANGED own

\* view.py:122 / view.py:133 `return mgr.get(svc_name)`; maploader.py:89-94, under self._lock:
\* returns _loaded[name] (set together with _map by Register), or raises ValueError
\* ("does not exist", maploader.py:93-94, unhandled at view.py:122/133) when the name is absent.
Get(p) ==
    /\ pc[p] = "get"
    /\ (IF registered = NONE
          THEN /\ pc' = [pc EXCEPT ![p] = "raised"]
               /\ UNCHANGED result
          ELSE /\ result' = [result EXCEPT ![p] = registered]
               /\ pc' = [pc EXCEPT ![p] = "done"])
    /\ UNCHANGED <<registered, own>>

Done ==
    /\ \A p \in Procs : pc[p] \in {"done", "raised"}
    /\ UNCHANGED vars

Next ==
    \/ \E p \in Procs : Contains(p) \/ Build(p) \/ Register(p) \/ Get(p)
    \/ Done

Spec == Init /\ [][Next]_vars

\* Promise 1: no request raises from svc (a ValueError here becomes a 500, view.py:101-106).
NoRaise == \A p \in Procs : pc[p] # "raised"

\* Promise 2: every request that finished uses the one registered service.
SameService == \A p \in Procs : pc[p] = "done" => (result[p] # NONE /\ result[p] = registered)

TypeOK ==
    /\ registered \in Procs \cup {NONE}
    /\ pc \in [Procs -> {"contains", "build", "register", "get", "done", "raised"}]
    /\ own \in [Procs -> Procs \cup {NONE}]
    /\ result \in [Procs -> Procs \cup {NONE}]
=============================================================================
