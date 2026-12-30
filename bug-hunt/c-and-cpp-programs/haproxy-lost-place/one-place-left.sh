#!/bin/bash
# usage: one-place-left.sh <haproxy> [first port] [maxconn] [seconds] [clients]
# 2 servers with "maxconn M". Long requests (web sockets, downloads) take all places but one on server a.
# Some clients (2) then send short requests, one after the other, with a random pause of 0 to 100 microseconds.
H=$1; P=${2:-8400}; M=${3:-10}; X=${4:-20}; C=${5:-2}; D=$(cd "$(dirname "$0")"; pwd); T=$(mktemp -d)
cat > "$T/back.cfg" <<END
global
  nbthread 1
defaults
  mode http
  timeout client 90s
  timeout server 90s
  timeout connect 2s
listen fast
  bind 127.0.0.1:$((P+2))
  use_backend slow if { path_beg /long }
  http-request return status 200 content-type text/plain string ok unless { path_beg /long }
backend slow
  server s 127.0.0.1:$((P+3))
END
cat > "$T/q.cfg" <<END
global
  nbthread 4
defaults
  mode http
  timeout client 90s
  timeout server 90s
  timeout connect 2s
  timeout queue 60s
listen f
  bind 127.0.0.1:$P
  balance roundrobin
  use-server a if { path /long-a }
  use-server b if { path /long-b }
  server a 127.0.0.1:$((P+2)) maxconn $M
  server b 127.0.0.1:$((P+3)) maxconn $M
listen ask
  bind 127.0.0.1:$((P+1))
  http-request return status 200 content-type text/plain lf-string "%[be_sess_rate(f)] requests/s, waiting %[queue(f)], running on a %[srv_conn(f/a)], on b %[srv_conn(f/b)], free places %[be_conn_free(f)]\n"
END
[ -x "$T/client" ] || gcc -O2 -pthread -o "$T/client" "$D/client.c"
python3 "$D/slow-server.py" $((X+8)) $((P+3)) & S=$!
"$H" -f "$T/back.cfg" >/dev/null 2>&1 & K=$!; "$H" -f "$T/q.cfg" >/dev/null 2>&1 & Q=$!; sleep 1
for i in $(seq $M); do curl -s -o /dev/null http://127.0.0.1:$P/long-b & [ $i -lt $M ] && curl -s -o /dev/null http://127.0.0.1:$P/long-a & done; sleep 1
"$H" -v | head -1 | cut -d' ' -f1-3; echo "  maxconn $M, $((2*M-1)) long requests, 1 place left, $C clients"
"$T/client" $P $C $X 100 > "$T/out" & A=$!; wait $A; cat "$T/out"; echo "  then: $(curl -s http://127.0.0.1:$((P+1))/)"
kill $Q $K $S 2>/dev/null; rm -r "$T"
