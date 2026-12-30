# HAProxy keeps requests waiting, and then answers 503, while its servers have free places

Status: **reproduced on the newest HAProxy** (3.6-dev2, c76e1c4c0, Dec 28, 2026) and on 2.8.30 from Ubuntu 24.04.
No report found, see "Not checked".

## What you see

2 servers, each `minconn 1 maxconn 10`, `fullconn 20`, `balance roundrobin`. 20 requests arrive together, each takes
8 seconds. After 2 seconds HAProxy itself says:

```
waiting 18, running on a 1, on b 1, free places by HAProxy's own count 18
```

18 waiting, 18 free. After `timeout queue` the 18 get a 503. The servers were almost idle.

## Two beliefs about one value

The value: how many requests a server may run now (`srv_dynamic_maxconn()`).

- **minconn (src/queue.c, May 2006):** "The limit follows the load: connections in the backend x maxconn / fullconn."
  So a request that arrives, and even one that waits, raises the limit of every server.
- **The arrival path (src/backend.c, 82cd5c13a, September 2020):** "If there's some queue on the backend, we know it's
  because all servers are full." So it does not ask the servers. It puts the new request behind the others.
- **The end of the arrival path (src/backend.c):** looking at the queue once more is "not needed for backend queues".

The queue is looked at when a request **ends**. A limit that grows because a request **arrives** wakes nobody.

## Steps

`maxconn 10`, `fullconn 20`, so the limit is connections / 2, at least 1.

| Request | connections | limit per server | running a + b | waiting | free places |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 + 0 | 0 | 1 |
| 2 | 2 | 1 | 1 + 1 | 0 | 0 |
| 3 | 3 | 1 | 1 + 1 | 1 | 0 |
| 4 | 4 | 2 | 1 + 1 | 2 | 2 |
| 10 | 10 | 5 | 1 + 1 | 8 | 8 |
| 20 | 20 | 10 | 1 + 1 | 18 | 18 |

Request 4 is the hard step. It raises the limit from 1 to 2, sees that request 3 is waiting, and waits too.

## Who meets it

- `minconn` on the servers, with `balance roundrobin`, `static-rr` or `first`. The manual recommends minconn with
  fullconn for normal and heavy loads.
- The queue moves again when any request ends. So short requests hide it. **Long ones show it:** web sockets, long
  polling, downloads, databases in TCP mode.
- With leastconn and the other methods only the requests that queued first are left behind, 1 of 20 here.

`steady.sh`: a new connection every 0.25 seconds, 60 in all, 20 seconds each.

| | served | 503 |
|---|---|---|
| today | 2 | 58 |
| with trial-fix.diff | 20 (all the places there are) | 40 |

## Since when

| Version | answered 200 | 503 |
|---|---|---|
| b88ae1802, one commit before | 19 | 1 |
| 82cd5c13a, "skip LB when we know the backend is full" (2.3) | 2 | 18 |
| 2.8.30 | 2 | 18 |
| c76e1c4c0, newest | 2 | 18 |
| newest with trial-fix.diff | 20 | 0 |

Three neighbours of this bug were repaired on Dec 8, 2026: d59575fbb (server without maxconn), 2f3010432 (stop after 200
requests) and ee47e1aad (backup servers). Each of them left requests waiting next to a free server. None of them
touches minconn.

## Run it

- `free-places.sh <haproxy> [balance] [first port]`: the first table, 20 seconds.
- `steady.sh <haproxy> [first port]`: the second one, 40 seconds.

They need curl and python3, and use only 127.0.0.1.

## Model

`QueueLimit.tla`, checked with TLC. The rule: nobody waits while a server has a free place.

- `knownbug.cfg`: a server that comes up and does not look at the queue (repaired Dec 8, 2026 for servers without
  maxconn). The model finds it.
- `today.cfg`: finds this bug in 5 states.
- `fixed.cfg`: 290 states, no error.
- `nominconn.cfg`: minconn = maxconn, 310 states, no error. So the moving limit is the cause.

## AI rule of the project

CONTRIBUTING says nothing about AI. 35 commits since October 2026 name an AI as co-author, so it is accepted in
practice. Ask on the mailing list or say it in the commit message.

## Not checked

- HAProxy's own test suite was not run with the trial fix. The fix asks every server with a minconn each time a request
  queues, which costs time with hundreds of servers. The maintainers may prefer another place.
- Searched: the issues and pull requests on GitHub, two web searches. A forum post of February 2016 describes the same
  picture ("adding to queue even if maxconn is not reached"). The answer was to remove minconn. It is older than the
  2020 change, so it can only be the milder form.
- The mailing list archive was not searched.
