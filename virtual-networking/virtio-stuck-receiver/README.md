# Two ways the virtio_net receiver gets stuck

**Status:** find 1 reproduced on an unmodified kernel. Find 2 **not proven** on a real machine, model only.
Nothing here has been sent to anyone.

Source checked: mainline Linux f69035c81d74 (Dec 29, 2026). Written Dec 30, 2026.

## The answer

| | Find 1: late "off" after hand-over | Find 2: late write (Cloudflare's shape) |
|---|---|---|
| Is it real? | Yes. The unchanged kernel stopped receiving in a test machine | Yes in the kernel's memory model. Not seen on a real machine |
| Kind of bug | Ownership. One task keeps changing a setting after it gave the job away | Memory ordering |
| Which processors | All, x86 included | ARM64 and others that may reorder two writes. Not x86 |
| Settings needed | Threaded receive on, and one program that busy-polls | Threaded receive on |

## Four words you need

- **NAPI**: the job "empty the receive ring". Only one owner may run it at a time.
- **Threaded receive**: the job runs in its own kernel thread, `napi/eth0-N`, which can be on any processor. Switched on with `echo 1 > /sys/class/net/eth0/threaded`. Off by default.
- **Busy polling**: a program does not sleep while it waits. It runs the job itself for some microseconds (`SO_BUSY_POLL`), then sleeps.
- **The flag**: a number in memory shared with the host. 0 means "interrupt me when a packet comes". 1 means "do not interrupt me".

The rule that must always hold: **if nobody owns the job, the flag must be 0.** If the flag is 1 and nobody owns the job, no packet can ever wake the receiver.

## Find 1, step by step

Ring of 256 places. Program X busy-polls. Program Y is ordinary. Both use the same queue. Packets 1 to 100 are done.

| Step | Who | What it does | Owner of the job | Flag |
|---|---|---|---|---|
| 1 | X | Its 50 microseconds are over. It runs the job one last time and finds the ring empty | X | 1 |
| 2 | X | Writes flag = 0, because it is about to stop | X | **0** |
| 3 | Host | Puts packet 101 in the ring, reads 0, sends an interrupt | X | 0 |
| 4 | Interrupt | Sees that X still owns the job, so it leaves a note: MISSED | X | 0 |
| 5 | X | `napi_complete_done()` finds the note. It gives the job to the thread, wakes it, and returns "false" | **thread** | 0 |
| 6 | Thread | Writes flag = 1, takes packet 101, writes flag = 0, finishes the job | nobody | **0** |
| 7 | X | Now acts on "false": writes flag = 1 | nobody | **1** |
| 8 | Host | Puts packet 102 in, reads 1, sends no interrupt | nobody | 1 |
| 9 | Host | Packets 103 to 357 fill all 256 places. Everything after that is dropped | nobody | 1 |

Step 7 is the bug. X changed the flag after it had given the job away in step 5.

The code is `virtqueue_napi_complete()` in `drivers/net/virtio_net.c`:

```c
opaque = virtqueue_enable_cb_prepare(vq);        /* step 2 */
if (napi_complete_done(napi, processed)) {       /* step 5 */
        ...
} else {
        virtqueue_disable_cb(vq);                /* step 7 */
}
```

With the newer interrupt style (event index) the flag is replaced by a number: "interrupt me at packet N". Step 7 then writes N = 0, which has already gone by. The result is the same.

### Who believed what

- **2017, commit fdaa767aefc1**: "If it returns false, I will run the job again, so I can turn interrupts off." True then. The next run was on the same processor and could not start until the caller had finished.
- **2021, commit 29863d41bb6e**: "The job can run in a thread on any processor." Also right. Nobody went back to the 2017 line.

### What I ran

An unmodified kernel in a 4-processor x86 test machine (QEMU, no hardware acceleration). 3000 packets a second to Y, and one to X after every 7th. No delay was added to the kernel.

| Kernel | Threaded receive | Busy polling | Runs that got stuck | Stuck after |
|---|---|---|---|---|
| Unmodified | on | on | **10 of 15** | 2 to 20 seconds |
| Unmodified | off | on | 0 of 4 | |
| Unmodified | on | off | 0 of 2 | |
| With the fix | on | on | **0 of 12** | |

Runs that did not get stuck lasted 40 seconds. The 15 cover both ring layouts, with and without event index, and each of the four got stuck at least once.

At the stall the receive counters stood still for 8 more seconds while the sender kept sending. Sending 200 packets out worked and changed nothing. Switching threaded receive off changed nothing. One more busy poll brought the waiting packets out. Taking the interface down and up also did.

The kernel memory model gives the same answer with a full barrier between all steps: stuck is reachable as the code stands, and never without step 7. So this is not a memory ordering bug.

### The fix

X leaves the flag alone when the job may already be running in the thread. The thread turns the flag off itself at the start of every run (since commit 1eb8fc67ca41, June 2026), so nothing is lost.

```c
} else if (!READ_ONCE(napi->thread) || napi->thread == current) {
        virtqueue_disable_cb(vq);
}
```

### Say it out loud

"When a busy-polling program stops, it tells the device to interrupt again, and then completes NAPI. If an interrupt came in between, completing hands NAPI to the kernel thread and returns false. The driver reads false as 'I still own it' and turns interrupts off. But the thread may have finished already on another CPU. Then interrupts are off, nobody is polling, and the queue is dead. The fix is that only the owner may touch the flag."

### Questions you may get

1. **Why not a lock?** Ownership of NAPI is already the lock. The bug is touching the flag after giving it up.
2. **Why not remove the else branch?** With delayed interrupts (`napi_defer_hard_irqs`) nobody owns the job and a timer is running. There the flag must stay 1, or the delay does nothing.
3. **Why did testing miss it?** A program that busy-polls again repairs it within microseconds. It shows only when the busy-polling program sleeps while other traffic uses the same queue. My first test had one program and never got stuck.
4. **Does the sending side have it?** No. It writes the flag while it holds the send lock, and the thread needs that lock too.

## Find 2, step by step

This is the veth bug in virtio_net. No busy polling is needed. The thread is still awake from its last run.

| Step | Who | What it does | Flag that everyone sees |
|---|---|---|---|
| 1 | Processor A | Takes the interrupt for packet 101 and claims the job | 0 |
| 2 | Processor A | Writes flag = 1. The write waits inside A | 0 |
| 3 | Processor A | Sets the bit "thread, this is yours". The bit becomes visible first | 0 |
| 4 | Thread on B | Sees the bit, takes packet 101, writes flag = 0, finishes | 0 |
| 5 | Processor A | Its old write from step 2 lands | **1** |
| 6 | Host | Puts packet 102 in, reads 1, sends no interrupt | 1 |

A barrier between steps 2 and 3 makes the 1 visible before the bit. Then the thread's 0 always comes last.

What the model says (herd7 7.58, the kernel's own model from this source tree, and herd7's ARM64 model):

| Test | Without the barrier | With it |
|---|---|---|
| veth, to check my setup against the known fix | stuck possible | never |
| virtio, no event index (both ring layouts run the same steps) | stuck possible | never |
| virtio, split ring, event index | stuck possible | never |
| virtio, packed ring, event index | stuck possible | never |
| ARM64: veth | stuck possible | never |
| ARM64: virtio, no event index | stuck possible | never |
| ARM64: virtio, event index, cut-down test | stuck possible | never |

One warning for old kernels: without commit 1eb8fc67ca41 the barrier alone is not enough when the thread finds an empty ring. They need that commit too.

I also compiled the driver for ARM64 and read the machine code: the flag write (`strh`) and the bit (`stset`) have no barrier between them.

To see the result, I built a test kernel that lands the flag write 300 microseconds late. Receiving stopped within 3 seconds. Sending did not bring it back, and a busy poll did. That shows what happens after step 5. It does not show how often step 5 happens.

**Who can hit it:** an ARM64 guest with threaded receive on. Event index makes it rarer, because the flag write is then normally skipped.

- The Linux host side (vhost) and QEMU offer event index by default.
- NVIDIA's virtio-net guide shows a BlueField device whose feature list leaves it out. The feature table in Linux's mlx5 vDPA driver has no entry for it either.
- In this source tree, only a few drivers switch threaded receive on by themselves: WireGuard, mlxsw, atl1c, ath10k, ath12k and ravb on one-processor machines. virtio_net is not one of them, so an administrator has to do it.

**Same cause elsewhere:** `virtio_can` uses a copy of the same helper. Of the 117 places where drivers claim and then schedule this job, most write to a device register or do nothing in between. I count these as part of this one find and stopped there.

## What I could not check

- lore.kernel.org and git.kernel.org refused access, so the mailing lists were not searched for a newer fix.
- No KVM here, so every run used an emulated processor that shared the machine with other work. The times say nothing about real hardware.
- No ARM64 machine, so find 2 was never seen for real.
- The kernel's selftests were not run on the patches.

## Files

- `patches/1-virtio_net-busy-poll-handover.patch`: find 1.
- `patches/2a-net-core-barrier.patch`: find 2, fixed once in the shared code. One line covers every driver.
- `patches/2b-virtio_net-barrier.patch`: find 2, fixed in the driver only. Easier to copy into old kernels, but it is the third patch of the same shape.
- `litmus/`: the model tests, with `RESULTS.txt`.

The test machine that stops a receiver is not published here.
