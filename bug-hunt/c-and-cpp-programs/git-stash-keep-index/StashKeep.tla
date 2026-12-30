------------------------------ MODULE StashKeep ------------------------------
(* git stash push with submodule.recurse = true. app = files of the main        *)
(* project, lib = files inside a submodule. Both hold a change of the user.    *)
EXTENDS Naturals
CONSTANTS Keep,              \* git stash push --keep-index?
          ResetGoesIntoLib,  \* does the inner "git reset --hard" go into the submodule? (yes before Oct 2019)
          CheckoutGoesIntoLib \* does the inner "git checkout --no-overlay" go into it? (yes today)
VARIABLES pc, app, lib, stash
vars == <<pc, app, lib, stash>>
Init == pc = "save" /\ app = "mine" /\ lib = "mine" /\ stash = {}
Save == pc = "save" /\ stash' = {"app"} /\ pc' = "reset" /\ UNCHANGED <<app, lib>>   \* stash saves only app
Reset == pc = "reset" /\ app' = "old" /\ lib' = (IF ResetGoesIntoLib THEN "old" ELSE lib)
         /\ pc' = (IF Keep THEN "checkout" ELSE "done") /\ UNCHANGED stash
Checkout == pc = "checkout" /\ lib' = (IF CheckoutGoesIntoLib THEN "old" ELSE lib) /\ pc' = "done" /\ UNCHANGED <<app, stash>>
Next == Save \/ Reset \/ Checkout
Spec == Init /\ [][Next]_vars
NothingLost == (app = "mine" \/ "app" \in stash) /\ (lib = "mine" \/ "lib" \in stash)
=============================================================================
