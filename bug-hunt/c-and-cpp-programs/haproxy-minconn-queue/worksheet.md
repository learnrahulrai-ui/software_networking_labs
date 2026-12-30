# Worksheet: 18 waiting, 18 free

No solution here. Read the code twice before you write.

## Phrases and attacks

1. Phrase: "if there's some queue on the backend, with certain algos **we know it's because all servers are full**"
   (src/backend.c, assign_server)
   - When was that true for the last time: now, or when the waiting request arrived?
   - List everything that can make a server "not full" again. Which of these wake the queue?
   - Does it depend on the balance method? Compare roundrobin and leastconn.
2. Phrase: "**beconn * maxconn / fullconn**" (src/queue.c, srv_dynamic_maxconn)
   - Which events change `beconn`? In which direction?
   - Is a waiting request counted in it?
3. Phrase: "**Not needed for backend queues**, already handled in assign_server_and_queue()" (src/backend.c)
   - What exactly is handled there? Look at `ready_srv` and at the value of `served` that it asks for.

## Value table

`minconn 1 maxconn 10`, `fullconn 20`, 2 servers. No request ends.

| Request | beconn | limit per server | running a | running b | waiting | free places |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| 4 | | | | | | |
| 10 | | | | | | |
| 20 | | | | | | |

Which row is the hard one? Why?

Do the table again for `minconn 100 maxconn 1000`, `fullconn 10000`, the example of the manual, with requests 200, 201,
1000, 1010 and 2000.

## Code

`git grep -n process_srv_queue src`. For each caller: which event does it stand for?
