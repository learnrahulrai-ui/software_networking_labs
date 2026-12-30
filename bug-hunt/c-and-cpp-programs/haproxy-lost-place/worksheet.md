# Worksheet: the request that came a moment too late

No solution here. Read the code twice before you write.

## Phrases and attacks

1. Phrase: "**There's a TOCTOU here**: it may happen that between the moment we decided to queue the request and the
   moment it was done, **the last active request in the backend ended**" (src/backend.c, assign_server_and_queue)
   - "Last in the backend": what if the last one on this server ended, and another server still works?
   - Who sets `ready_srv`? Write down all the conditions. Is that function called at all when the queue is empty?
2. Phrase: "**another stream will be running, and will dequeue us eventually**" (the same comment)
   - Which streams can wake the queue for which server?
   - How long is "eventually" for a web socket?
3. Phrase: "if there's some queue on the backend, **we know it's because all servers are full**" (assign_server)
   - One forgotten request is in the queue. What happens to the next one? To the next 1,000?

## Value table

2 servers a and b, `maxconn 1`, roundrobin. L runs on b for an hour. Y and N are short.

| Step | who | served a | served b | queueslength | in the queue | ready_srv |
|---|---|---|---|---|---|---|
| 1 | Y runs on a | | | | | |
| 2 | N asks a and b | | | | | |
| 3 | Y ends | | | | | |
| 4 | Y's thread looks at the queue | | | | | |
| 5 | N is queued | | | | | |
| 6 | N looks at ready_srv | | | | | |
| 7 | the next request arrives | | | | | |

Which row is the hard one? Why? Do the table again without L. Which row changes?

## Code

`git grep -n may_dequeue_tasks src`. At which moment does each caller look?
