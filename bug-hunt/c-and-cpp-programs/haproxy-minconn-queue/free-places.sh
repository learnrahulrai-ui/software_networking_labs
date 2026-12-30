#!/bin/bash
# usage: free-places.sh <haproxy> [balance] [first port]
# 20 requests arrive together, each takes 8 seconds.
# 2 servers with "minconn 1 maxconn 10", "fullconn 20": at 20 connections each server may run 10.
H=$1; B=${2:-roundrobin}; P=${3:-8090}; D=$(cd "$(dirname "$0")"; pwd); T=$(mktemp -d)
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
  balance $B
  fullconn 20
  server a 127.0.0.1:$((P+2)) minconn 1 maxconn 10
  server b 127.0.0.1:$((P+3)) minconn 1 maxconn 10
listen ask
  bind 127.0.0.1:$((P+1))
  http-request return status 200 content-type text/plain lf-string "after 2 s: waiting %[queue(f)], running on a %[srv_conn(f/a)], on b %[srv_conn(f/b)], free places by HAProxy's own count %[be_conn_free(f)]\n"
END
python3 "$D/slow-server.py" 8 $((P+2)) $((P+3)) & S=$!
"$H" -f "$T/q.cfg" >/dev/null 2>&1 & Q=$!; sleep 1
for i in $(seq 20); do curl -s -o /dev/null -w "%{http_code} %{time_total}\n" http://127.0.0.1:$P/ > "$T/a.$i" & sleep 0.02; done
sleep 2; R=$(curl -s http://127.0.0.1:$((P+1))/); sleep 15
echo "$("$H" -v | head -1 | cut -d' ' -f1-3), balance $B"; echo "  $R"
cat "$T"/a.* | awk '{c[$1" after "int($2+0.5)" s"]++}END{for(k in c)print "  answer",k": "c[k]" requests"}' | sort
kill $Q $S; rm -r "$T"
