# UDP: one thread sleeps while a packet waits for it

**Status:** reproduced on Linux 6.18.44 from an ordinary program. Same code on f69035c81d7.
Weak harm: it heals when the next packet comes or the busy thread reads again.

**Class:** lost wake-up (1 of 5).

## The key phrase

`net/core/datagram.c`, just before a reader goes to sleep:

    if (READ_ONCE(queue->prev) != skb)
            goto out;

"Something came in, don't sleep." It looks at one queue. UDP has had two since 2017.

| Queue | Who fills it | Looked at before sleeping |
|---|---|---|
| `sk_receive_queue` | the network | yes |
| `reader_queue` | a reader, which moves everything over in one go | **no** |

## Steps

Threads X and Y read the same socket.

| Step | What happens | Network queue | Reader queue | X | Y |
|---|---|---|---|---|---|
| 1 | X finds nothing | 0 | 0 | about to sleep | busy |
| 2 | Packets 1 and 2 come. Nobody sleeps yet, so nobody is woken | 2 | 0 | about to sleep | busy |
| 3 | Y reads. It moves both over and takes packet 1 | 0 | 1 | about to sleep | works on 1 |
| 4 | X looks at the network queue: 0. It sleeps | 0 | **1** | **asleep** | works on 1 |

Packet 2 waits. X was free to take it.

**The hard step is 3:** the packets leave the only place X will look at.

## Result

    ./two_readers 60000 8000 2 40
    rounds=60000 stranded=58

    58 / 60000 = 0.1 % of rounds, with the timing aimed at the gap

The waiting packet shows in `SIOCINQ` while X sits in `recv()`.
Without the 40 extra packets that widen the gap: 1 of 60000.

## Does it heal?

- Yes, when Y comes back to `recv()`. It takes packet 2 itself.
- Yes, when packet 3 comes. X is woken.
- **No**, when Y waits for what packet 2 says and the sender has nothing more to send.

A server with several threads on one busy socket never notices.

## The model

    java -cp tla2tools.jar tlc2.TLC -deadlock -config as-is.cfg TwoReaders.tla

- `as-is`: found in 7 states, same order as the table.
- `fixed` (the last look covers both queues): 120 states, no error.

## Run it

    gcc -O2 -pthread two_readers.c -o two_readers
    ./two_readers 60000 8000 2 40

The runs above were in a private network namespace with packet steering on for `lo`
(`echo 2 > /sys/class/net/lo/queues/rx-0/rps_cpus`). Without it: 0 of 20000.

## Not checked

- The full netdev mailing list: lore.kernel.org refused access. A web search found no report.
