#!/bin/bash
# usage: steady.sh <haproxy> [first port]
# One new long connection every 0.25 seconds, 60 in all, each lasts 20 seconds (a web socket, a download).
# Same 2 servers as free-places.sh. A request that waits longer than 5 seconds gets a 503.
H=$1; P=${2:-8200}; D=$(cd "$(dirname "$0")"; pwd); T=$(mktemp -d)
cat > "$T/q.cfg" <<END
global
  nbthread 2
defaults
  mode http
  timeout client 60s
  timeout server 60s
  timeout connect 2s
  timeout queue 5s
listen f
  bind 127.0.0.1:$P
  balance roundrobin
  fullconn 20
  server a 127.0.0.1:$((P+2)) minconn 1 maxconn 10
  server b 127.0.0.1:$((P+3)) minconn 1 maxconn 10
listen ask
  bind 127.0.0.1:$((P+1))
  http-request return status 200 content-type text/plain lf-string "waiting %[queue(f)], running %[srv_conn(f/a)] + %[srv_conn(f/b)], free places by HAProxy's own count %[be_conn_free(f)]\n"
END
python3 "$D/slow-server.py" 20 $((P+2)) $((P+3)) & S=$!
"$H" -f "$T/q.cfg" >/dev/null 2>&1 & Q=$!; sleep 1
for i in $(seq 60); do curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:$P/ > "$T/a.$i" & sleep 0.25
  [ $((i % 20)) = 0 ] && echo "  after $((i/4)) s: $(curl -s http://127.0.0.1:$((P+1))/)" >> "$T/log"; done
sleep 22; "$H" -v | head -1 | cut -d' ' -f1-3; cat "$T/log"
cat "$T"/a.* | sort | uniq -c | awk '{print "  answer",$2": "$1" of 60"}'; kill $Q $S; rm -r "$T"
