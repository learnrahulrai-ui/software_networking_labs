unshare -n sleep 777 & a=$!; unshare -n -u sleep 777 & b=$!; sleep 777 & c=$!; sleep .3; for i in a b c; do p=${!i}; echo "$i net=$(readlink /proc/$p/ns/net) uts=$(readlink /proc/$p/ns/uts)"; done
nsenter -t $b -n sleep 777 & d=$!; sleep .2; echo "d net=$(readlink /proc/$d/ns/net) uts=$(readlink /proc/$d/ns/uts)"; echo "b=$b d=$d"
echo "same net AND uts as b:"; pgrep --ns $b --nslist net,uts sleep; echo "order uts,net:"; pgrep --ns $b --nslist uts,net sleep; kill $a $b $c $d; pgrep --version
