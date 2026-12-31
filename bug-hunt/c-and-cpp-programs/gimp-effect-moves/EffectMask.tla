----------------------------- MODULE EffectMask -----------------------------
(* One photo layer with a blur on a selected part. All positions are numbers on one line.
   The secret lies 2 to the right of the photo's left edge. *)
EXTENDS Integers
CONSTANTS Fixed,      \* TRUE: the mask moves with the layer, and the distance is set again (trial fix)
          JuneFix     \* TRUE: the correction of June 2026 for a changed layer size is there
VARIABLES photo,      \* where the photo lies in the image
          layer,      \* where the layer begins (the layer can be larger than the photo)
          mask,       \* where the blur lies, as stored: in image positions
          dist        \* the distance that the running effect remembers: the layer's place when it was last set
vars == <<photo, layer, mask, dist>>
Steps == {-2, 2}
Small(x) == x \in -4..4
Secret   == photo + 2
OnScreen == mask - dist + layer          \* the running effect counts from the layer's edge
InFile   == mask                         \* save, export and duplicate read the mask as image positions

Init == photo \in {0, 2} /\ layer = photo /\ mask = photo + 2 /\ dist = layer
Move(d) == /\ Small(photo + d) /\ Small(layer + d)          \* also Canvas Size: it moves every layer
           /\ photo' = photo + d /\ layer' = layer + d
           /\ IF Fixed THEN mask' = mask + d /\ dist' = layer + d ELSE UNCHANGED <<mask, dist>>
Resize(d) == /\ Small(layer - d)                            \* the layer gets a new left edge, the photo stays
             /\ layer' = layer - d /\ UNCHANGED photo
             /\ IF Fixed THEN dist' = layer - d /\ UNCHANGED mask
                ELSE /\ mask' = IF JuneFix THEN mask + d ELSE mask
                     /\ UNCHANGED dist
Next == \E d \in Steps : Move(d) \/ Resize(d)
Spec == Init /\ [][Next]_vars
ScreenHides == OnScreen = Secret
FileHides   == InFile = Secret
=============================================================================
