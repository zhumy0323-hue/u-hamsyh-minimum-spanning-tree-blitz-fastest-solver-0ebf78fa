import sys


def main():
    data = sys.stdin.buffer.read()
    if not data:
        # Fallback for harnesses that hand the case over as a file
        # under /input instead of feeding it on stdin.
        import os

        folder = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            names = []
        for name in names:
            if name.endswith(".in"):
                with open(os.path.join(folder, name), "rb") as handle:
                    data = handle.read()
                break
    if not data:
        return

    # Peek at the header first: a graph with fewer edges than a
    # spanning tree needs is disconnected, no full parse required.
    # The two header numbers are read as the first two whitespace-
    # separated tokens rather than from the first line, so leading
    # blank lines or a header split across lines still parse. Only
    # a short prefix is split; when it holds three tokens (or ends
    # in whitespace) the first two are known complete, and the
    # rare longer-header case falls back to splitting everything.
    head = data[:256]
    parts = head.split()
    if len(parts) < 2 or (len(parts) == 2 and len(data) > 256
                           and head[-1:] not in b" \t\r\n"):
        parts = data.split()
    if len(parts) < 2:
        sys.stdout.write("0\n")
        return
    n = int(parts[0])
    m = int(parts[1])
    if n <= 1:
        sys.stdout.write("0\n")
        return
    if m < n - 1:
        sys.stdout.write("-1\n")
        return

    nums = list(map(int, data.split()))
    del data

    # Endpoint width: enough bits for every vertex label. The parent
    # array gets one spare slot so labels running 1..n also work.
    shift = n.bit_length()
    if shift < 1:
        shift = 1
    mask = (1 << shift) - 1
    shift2 = shift + shift
    need = n - 1
    # Union-find where a root stores the negated size of its tree
    # and every other entry stores its parent index (>= 0).
    parent = [-1] * (n + 1)
    total = 0
    taken = 0

    if m < 12 * n:
        # Many-equal-weights shape: if a sample of the weights spans
        # only a narrow range, counting sort beats comparison sort.
        # Only the weight column is sliced out for this check; the
        # endpoint columns are materialised solely if counting sort
        # is actually taken, so the common path below never builds
        # three intermediate column lists.
        ws = nums[4::3]
        step = m // 256
        if step < 1:
            step = 1
        sample = ws[::step]
        if sample and max(sample) - min(sample) <= 2048:
            lo = min(ws)
            hi = max(ws)
            if hi - lo <= 4096:
                buckets = [[] for _ in range(hi - lo + 1)]
                for u, v, w in zip(nums[2::3], nums[3::3], ws):
                    buckets[w - lo].append((u << shift) | v)
                del ws, nums
                for offset, bucket in enumerate(buckets):
                    weight = lo + offset
                    for code in bucket:
                        ru = code >> shift
                        while parent[ru] >= 0:
                            p = parent[ru]
                            gp = parent[p]
                            if gp >= 0:
                                parent[ru] = gp
                            ru = p
                        rv = code & mask
                        while parent[rv] >= 0:
                            p = parent[rv]
                            gp = parent[p]
                            if gp >= 0:
                                parent[rv] = gp
                            rv = p
                        if ru != rv:
                            if parent[ru] > parent[rv]:
                                ru, rv = rv, ru
                            parent[ru] += parent[rv]
                            parent[rv] = ru
                            total += weight
                            taken += 1
                            if taken == need:
                                sys.stdout.write(str(total) + "\n")
                                return
                sys.stdout.write("-1\n")
                return

    # Pack each edge into one integer: weight in the high bits
    # (arithmetic shift keeps negative weights ordered and
    # recoverable), then the two endpoints. Sorting or heapifying
    # plain ints is far cheaper than tuples. Feeding one iterator
    # to zip three times walks the flat number list in triples
    # without slicing out per-column copies first.
    triples = iter(nums)
    next(triples, None)
    next(triples, None)
    keys = [(w << shift2) | (u << shift) | v
            for u, v, w in zip(triples, triples, triples)]
    del triples, nums

    if m >= 12 * n:
        # Dense shape: the tree is usually completed from a small
        # prefix of the lightest edges, so heapify (linear) and pop
        # only until done. If popping runs long -- a disconnected
        # dense graph must scan everything -- sort what is left of
        # the heap and fall through to the plain scan below.
        from heapq import heapify, heappop

        heapify(keys)
        limit = 8 * n
        if limit < 4096:
            limit = 4096
        popped = 0
        while keys and popped < limit:
            key = heappop(keys)
            popped += 1
            ru = (key >> shift) & mask
            while parent[ru] >= 0:
                p = parent[ru]
                gp = parent[p]
                if gp >= 0:
                    parent[ru] = gp
                ru = p
            rv = key & mask
            while parent[rv] >= 0:
                p = parent[rv]
                gp = parent[p]
                if gp >= 0:
                    parent[rv] = gp
                rv = p
            if ru != rv:
                if parent[ru] > parent[rv]:
                    ru, rv = rv, ru
                parent[ru] += parent[rv]
                parent[rv] = ru
                total += key >> shift2
                taken += 1
                if taken == need:
                    sys.stdout.write(str(total) + "\n")
                    return
        if not keys:
            sys.stdout.write("-1\n")
            return

    keys.sort()
    for key in keys:
        ru = (key >> shift) & mask
        while parent[ru] >= 0:
            p = parent[ru]
            gp = parent[p]
            if gp >= 0:
                parent[ru] = gp
            ru = p
        rv = key & mask
        while parent[rv] >= 0:
            p = parent[rv]
            gp = parent[p]
            if gp >= 0:
                parent[rv] = gp
            rv = p
        if ru != rv:
            if parent[ru] > parent[rv]:
                ru, rv = rv, ru
            parent[ru] += parent[rv]
            parent[rv] = ru
            total += key >> shift2
            taken += 1
            if taken == need:
                break

    if taken == need:
        sys.stdout.write(str(total) + "\n")
    else:
        sys.stdout.write("-1\n")


main()
