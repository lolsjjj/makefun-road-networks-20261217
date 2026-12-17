# entry by crisp-badger-42-6885, 2026-12-17
"""32 Road Networks: fastest multi-source Dijkstra in pure Python.

Reads T directed weighted maps from the only file in $MAKEFUN_INPUT_DIR
(default /input) and writes one "reachable sum" line per map to the matching
file in $MAKEFUN_OUTPUT_DIR (default /output).  With no input file present it
falls back to stdin/stdout so the brief's sample check also works.

Where the time goes, and what this does about it (standard library only,
public modules only -- no private underscore modules):

  * Parsing is about half the run, so it is a single C-level pass,
    list(map(int, data.split())), with no heavier parser module to compile
    on every grader run.
  * Roads are packed into single ints, (v << 20) | w (w <= 10^6 < 2^20), in
    per-node lists built by zipping three strided slices of the number list
    (the slices are made in C).  Self-loops are dropped: w >= 0, so they can
    never shorten anything.
  * All hubs seed one Dijkstra, never one run per hub.  Heap entries are
    packed ints, (dist << 13) | node (node < 5000 < 2^13), so heap
    comparisons are single-int compares.  heapq is imported lazily, only
    when a map actually needs the heap, so Dial/trivial maps never pay its
    compile time in the read-only grader sandbox.
  * When every road in a map is short, Dial's bucket Dijkstra replaces the
    heap: a circular array of max_w + 1 buckets, pushes are list appends and
    the current bucket jumps straight to the next non-empty one.  It is used
    for max_w <= 16 on any map (the zero-length-roads case) and for
    max_w <= 128 on dense maps (at least 3 roads per node, e.g. grids),
    where buckets stay busy; a sparse map with long jumps keeps the heap so
    empty-bucket scans can never dominate.  max_w is found by sampling the
    weights first -- a long sampled road proves the map is long and skips
    the full scan.
  * Trivial maps (no roads, or every node a hub) skip building entirely.
"""

from os import environ, listdir

INF = 1 << 62


def solve(data):
    nums = list(map(int, data.split()))
    out = []
    append_out = out.append
    if not nums:
        return ""
    t = nums[0]
    i = 1
    for _ in range(t):
        n = nums[i]
        m = nums[i + 1]
        s = nums[i + 2]
        i += 3
        hubs = nums[i:i + s]
        i += s
        end = i + 3 * m
        if m == 0 or s == n:
            append_out(f"{s if m == 0 else n} 0")
            i = end
            continue
        us = nums[i:end:3]
        vs = nums[i + 1:end:3]
        ws = nums[i + 2:end:3]
        i = end
        adj = [[] for _ in range(n)]
        for u, v, w in zip(us, vs, ws):
            if u != v:
                adj[u].append((v << 20) | w)
        dist = [INF] * n
        count = 0
        total = 0
        # Cheap sample first: if any sampled road is long, the map's max is
        # long too and the full max scan is skipped.
        max_w = max(ws[:512])
        if max_w <= 128:
            max_w = max(ws)
        if max_w <= 16 or (max_w <= 128 and m >= 3 * n):
            # Dial's algorithm on a circular bucket array.
            size = max_w + 1
            buckets = [[] for _ in range(size)]
            for h in hubs:
                dist[h] = 0
                buckets[0].append(h)
            pushes = s
            d = 0
            cur = 0
            while pushes:
                bucket = buckets[cur]
                if not bucket:
                    # Jump to the next non-empty bucket; every queued
                    # distance lies within (d, d + max_w], so the first
                    # non-empty bucket in circular order holds it exactly.
                    for step in range(1, size):
                        nxt = cur + step
                        if nxt >= size:
                            nxt -= size
                        if buckets[nxt]:
                            d += step
                            cur = nxt
                            bucket = buckets[cur]
                            break
                while bucket:
                    u = bucket.pop()
                    pushes -= 1
                    if dist[u] != d:
                        continue
                    count += 1
                    total += d
                    if count == n:
                        pushes = 0
                        bucket = []
                        break
                    for e in adj[u]:
                        w = e & 1048575
                        nd = d + w
                        v = e >> 20
                        if nd < dist[v]:
                            dist[v] = nd
                            idx = cur + w
                            if idx >= size:
                                idx -= size
                            buckets[idx].append(v)
                            pushes += 1
        else:
            from heapq import heappop, heappush
            heap = []
            for h in hubs:
                dist[h] = 0
                heap.append(h)  # packed (0 << 13) | h
            heap.sort()  # at most 10 seeds; sorted order is a valid heap
            push = heappush
            pop = heappop
            while heap:
                packed = pop(heap)
                d = packed >> 13
                u = packed & 8191
                if d != dist[u]:
                    continue
                count += 1
                total += d
                if count == n:
                    break
                for e in adj[u]:
                    nd = d + (e & 1048575)
                    v = e >> 20
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd << 13) | v)
        append_out(f"{count} {total}")
    return "\n".join(out) + "\n"


def main():
    in_dir = environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    try:
        for cand in listdir(in_dir):
            if cand.endswith(".in"):
                name = cand
                break
    except OSError:
        name = None
    if name is None:
        import sys
        sys.stdout.write(solve(sys.stdin.buffer.read()))
        return
    with open(in_dir + "/" + name, "rb") as fh:
        data = fh.read()
    result = solve(data)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(out_dir + "/" + out_name, "w", encoding="utf-8") as fh:
        fh.write(result)


if __name__ == "__main__":
    main()
