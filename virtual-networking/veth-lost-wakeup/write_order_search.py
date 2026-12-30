#!/usr/bin/env python3
"""Try every order in which each CPU's writes can become visible.

Rules of this small model:
  - writes by one CPU to different places may become visible in any order
  - writes by one CPU to the same place stay in order
  - a barrier waits until all of that CPU's earlier writes are visible
  - reads are not reordered, so this is weaker than herd7 with the kernel model
"""


def search(programs, start, is_stuck):
    """Return (states visited, shortest stuck run or None)."""
    first = (tuple(sorted(start.items())), ((),) * len(programs), (0,) * len(programs))
    seen, todo, best = set(), [(first, ())], None
    while todo:
        state, steps = todo.pop()
        if state in seen:
            continue
        seen.add(state)
        memory, pending, position = dict(state[0]), state[1], state[2]

        def push(mem, pend, pos, text):
            todo.append(((tuple(sorted(mem.items())), tuple(pend), tuple(pos)), steps + (text,)))

        for cpu, program in enumerate(programs):
            waiting = pending[cpu]
            for i, (place, value) in enumerate(waiting):
                if any(p == place for p, _ in waiting[:i]):
                    continue
                pend = list(pending)
                pend[cpu] = waiting[:i] + waiting[i + 1:]
                push({**memory, place: value}, pend, position, f"{'AB'[cpu]}: {place}={value} becomes visible")
            if position[cpu] == len(program):
                continue
            name, *args = program[position[cpu]]
            mem, pend, pos = dict(memory), list(pending), list(position)
            pos[cpu] += 1
            if name == "barrier" and waiting:
                continue
            if name == "write":
                pend[cpu] = waiting + ((args[0], args[1]),)
            if name == "atomic":
                mem[args[0]] = args[1]
            if name == "wait_until" and memory[args[0]] != args[1]:
                continue
            push(mem, pend, pos, f"{'AB'[cpu]}: {name} {' '.join(map(str, args))}")

        finished = all(position[c] == len(p) for c, p in enumerate(programs))
        if finished and not any(pending) and is_stuck(memory):
            if best is None or len(steps) < len(best):
                best = steps
    return len(seen), best


def veth(with_fix):
    sender = [("barrier",), ("write", "mark", 1)]
    if with_fix:
        sender.append(("barrier",))
    sender.append(("atomic", "thread_bit", 1))
    receiver = [
        ("wait_until", "thread_bit", 1),
        ("barrier",),
        ("atomic", "thread_bit", 0),
        ("write", "mark", 0),
        ("barrier",),
        ("atomic", "receiver_idle", 1),
    ]
    return search([sender, receiver], {"mark": 0, "thread_bit": 0, "receiver_idle": 0},
                  lambda m: m["receiver_idle"] == 1 and m["mark"] == 1)


if __name__ == "__main__":
    for label, with_fix in (("before the fix", False), ("with the fix", True)):
        states, run = veth(with_fix)
        print(f"veth {label}: {states} states, stuck = {'yes' if run else 'no'}")
        for step in run or ():
            print("   ", step)
