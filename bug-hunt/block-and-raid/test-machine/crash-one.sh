#!/bin/bash
# crash-one.sh "STACK=raid5 ROUNDS=6 KEEP=50" name : one power cut test in its own machine
R=$(dirname $(realpath $0)); S=$(mktemp $R/gen.XXXXXX); { echo "export $1"; cat $R/crash.sh; } > $S
$R/run.sh $S ${M:-3G} ${T:-58} > /tmp/crash.$2.log 2>&1; rm -f $S; echo "=== $2 [$1]"; grep -a "RESULT\|BAD\|cannot read\|does not\|live" /tmp/crash.$2.log | cut -c1-230 | head -${H:-5}
