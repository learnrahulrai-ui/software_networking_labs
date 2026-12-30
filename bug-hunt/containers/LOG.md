# Hunt log: containers, process exit, memory groups (Dec 30, 2026)

Tree: torvalds/linux f69035c81d74. Test machine: qemu, kernel built from that tree.

## Found

| Page | Newer change | Older reader | Years between | State |
|---|---|---|---|---|
| [Removed group still counts as frozen](removed-frozen-group/README.md) | 93618edf7538, May 2026 | 76f969e8948d, Apr 2019 | 7 | reproduced. Known: patch posted Nov 29, not merged |
| [Memory killer's blind spot](killer-blind-spot/README.md) | da13e0e72a73, Oct 2026 (same blind spot fixed in cgroup.kill) | f168a9a54ec3, Jul 2019 | 7 | reproduced. Known: patch posted Oct 26, not merged |

**Lesson from both:** 4 to 9 weeks after the newer change, somebody had posted the fix. So check posted patches first.
7392 posted memory-management patch sets are readable as pull refs of github.com/linux-mm/linux-mm.

## Ruled out, and why

- **Hide from the parent's memory killer by removing the old group:** no. The exited main thread keeps the removed group
  in the walk, so a limit on the common parent still finds the process. Tested (`same-parent.sh`).
- **A write to `cgroup.subtree_control` waits forever for an exiting process:** known. c367ce5b31ff (Sep 2026) made the
  wait interruptible and says that the wait itself stays.
- **sync misses a file that moves between two groups' write-back lists:** the code takes `wb_switch_rwsem` on every path
  read (move, cleanup, replace). No hole found.
- **A CPU-limited task is lost when it changes group or class while throttled:** read `enqueue_throttled_task`,
  `dequeue_throttled_task` and the limbo list. Every path takes the task off the list or runs it. No hole found.
