# HAProxy forgets a waiting request, and then every short request waits behind a long one

Status: **reproduced on the newest HAProxy** (3.6-dev2, c76e1c4c0, Dec 28, 2026) and on 2.8.30.
No report of this case found. A repair of its little brother exists since 2024.

## What you see

2 servers with `maxconn 1` and `balance roundrobin`. One long request (a web socket, a download) runs on server b. Two
clients send short requests one after the other, and server a answers them. After a while nothing moves any more:

```
no answer any more after 15392 requests, 1.6 seconds
```

Server a is idle. Both clients wait until `timeout queue`, or until the long request ends.

## Two beliefs about one queue

- **The arrival path (backend.c, July 2024, 5541d4995 and cda7275ef):** "It may happen that **the last active request in
  the backend** ended" just before a request was queued. Then `ready_srv` helps. Else "**another stream will be running,
  and will dequeue us eventually**".
- **The end of a request (`may_dequeue_tasks()`):** a server looks at the queue only when its own request ends.

The request that is still running may be on the other server, and it may be a long one.
Then the next requests come. "There's some queue on the backend, so we know all servers are full" (82cd5c13a, September
2020). So they join the queue too, and nobody asks server a again.

## Steps

`maxconn 1`. L is long and runs on b. Y and N are short.

| Step | a runs | b runs | in the queue | |
|---|---|---|---|---|
| 1 | Y | L | 0 | |
| 2 | Y | L | 0 | N asks: a full, b full |
| 3 | | L | 0 | Y ends, looks at the queue: empty |
| 4 | | L | 1 | N is queued. `ready_srv` is not set, because L is running |
| 5 | | L | 2 | the next request: "there's some queue", so it waits too |

Step 3 is the hard one: it has to fall between 2 and 4, a few microseconds.

## Who meets it

Be honest about this one: **a small group**.

- All places of the backend but one or a few are taken by long requests, with a low `maxconn`.
- The clients are quick and the servers answer fast.

| places per server | long requests | short clients | result, newest HAProxy |
|---|---|---|---|
| 1 | 1 | 2 | stopped after 15,392 and 351,558 requests (1.6 and 34.7 s) |
| 3 | 5 | 2 | stopped after 7,792, 110,708 and 3,124 requests (0.8, 36.6 and 1.2 s) |
| 10 | 19 | 2 or 8 | **did not stop** in 60 s, 688,854 and 123,593 requests |
| 1, leastconn | 1 | 2 | did not stop in 60 s, 408,488 requests |
| 1 or 3, with trial-fix.diff | 1 or 5 | 2 | did not stop in 90 s, 915,104 and 326,208 requests |

HAProxy 2.8.30 stopped after 31,529 (1 place) and 111,561 requests (3 places).
With `window.diff`, which makes the gap 50 microseconds wide, the newest one stops after 3 requests.

## Run it

`one-place-left.sh <haproxy> [first port] [places] [seconds] [clients]`. Needs gcc, curl and python3, uses 127.0.0.1 only.

## Model

`LostQueue.tla`, checked with TLC.

- `knownbug.cfg`: 1 server without `ready_srv`, the bug of July 2024. The model finds it.
- `today.cfg`: 2 servers, 1 long request: 2 requests wait next to an idle server, 11 states.
- `fixed.cfg`: 32,673 states, no error.

## Not checked

- HAProxy's own tests were not run with the fix. It asks every server each time a request is queued.
- With leastconn the later requests do ask server a, so only the forgotten one waits. That was not measured by itself.
- The mailing list was not searched.
- AI rule: nothing in CONTRIBUTING. 35 commits since October 2026 name an AI as co-author.
