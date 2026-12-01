01. Washington CSE333, original p7 and p14: https://courses.cs.washington.edu/courses/cse333/exams/cse333-26sp-final.pdf
02. Choose one exercise; do not open the original answer or MCQ proof.
03. Q04-A5: 16384 bytes; returns {4096,2048,-11,10240}; -11 = EAGAIN in this offline fixture.
04. After return 4096: accepted=____; remaining=____; next position=____. STOP; submit these three values before continuing.
05. After return 2048: accepted=____; remaining=____; next position=____.
06. After return -11: accepted=____; remaining=____; next position=____.
07. After return 10240: accepted=____; remaining=____; terminal state=____.
08. Draw a vertical payload range; mark the accepted prefix, then draw its boundary before each call. The fixture distinguishes requested from accepted work.
09. Compile partial_send.cpp; fill only advance(). Check empty, zero-progress, fatal-error cases separately.
10. Q02-B: source [spring,feathers]; destination [mouse]; capture actual addresses during the running test. The symbols below are illustrative, not debugger readings.
11. source slot 0 -> spring; slot 1 -> feathers; destination slot 0 -> mouse.
12. Draw owner -> toy and borrowed pointer -> toy before the printed erase operation. Fill the lifetime state after erase: ____.
13. Count live toys before transfer: ____; after transfer: ____; after scopes end: ____.
14. Compile ownership_transfer.cpp; fill only transfer_first(). Test empty source and aliasing before further edits.
15. Difficulty: partial progress accounting precedes ownership and exception safety; each next block requires the preceding state.
16. Failure predictions: F1 advance by requested instead of accepted; F2 negative result cast to unsigned; F3 zero-progress loop; F4 dangling borrow after erasure; F5 unowned interval during exception; F6 source and destination alias; F7 invalidated iterator reused.
