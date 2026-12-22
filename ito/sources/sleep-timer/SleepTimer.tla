--------------------------- MODULE SleepTimer ----------------------------
EXTENDS Naturals, FiniteSets

\* A finite example for the PRD. Each Set creates a fresh reservation.
\* Cancel cannot recall a callback that the scheduler has already queued.
CONSTANTS MaxTimers, RequireCurrent
VARIABLES playing, issued, active, pending, stoppedBy, ownerAtStop
vars == <<playing, issued, active, pending, stoppedBy, ownerAtStop>>

Init ==
  /\ playing = TRUE
  /\ issued = 0
  /\ active = 0
  /\ pending = {}
  /\ stoppedBy = 0
  /\ ownerAtStop = 0

SetTimer ==
  /\ playing /\ issued < MaxTimers
  /\ issued' = issued + 1
  /\ active' = issued + 1
  /\ pending' = pending \cup {issued + 1}
  /\ UNCHANGED <<playing, stoppedBy, ownerAtStop>>

Cancel ==
  /\ playing /\ active # 0
  /\ active' = 0
  /\ UNCHANGED <<playing, issued, pending, stoppedBy, ownerAtStop>>

Expire(k) ==
  /\ playing /\ k \in pending
  /\ pending' = pending \ {k}
  /\ UNCHANGED issued
  /\ IF active # 0 /\ (~RequireCurrent \/ k = active)
        THEN /\ playing' = FALSE
             /\ stoppedBy' = k
             /\ ownerAtStop' = active
             /\ active' = 0
        ELSE UNCHANGED <<playing, active, stoppedBy, ownerAtStop>>

Finished == ~playing \/ (issued = MaxTimers /\ pending = {} /\ active = 0)
Next ==
  \/ SetTimer
  \/ Cancel
  \/ \E k \in 1..MaxTimers : Expire(k)
  \/ Finished /\ UNCHANGED vars

TypeOK ==
  /\ playing \in BOOLEAN
  /\ issued \in 0..MaxTimers
  /\ active \in 0..issued
  /\ pending \subseteq 1..issued
  /\ stoppedBy \in 0..issued /\ ownerAtStop \in 0..issued

\* A stop must come from the reservation active just before delivery.
OnlyCurrentStops == playing \/ (stoppedBy # 0 /\ stoppedBy = ownerAtStop)
ActiveIsPending == active = 0 \/ (playing /\ active \in pending)
=========================================================================
