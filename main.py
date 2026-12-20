import os
from itertools import compress, repeat

# Maps (run_length - 1) to its ASCII digit for runs of 1..9.
# Runs of 10+ map to a zero placeholder, spliced with the real
# decimal count afterwards.
_DIGIT = bytes(i + 49 if i < 9 else 0 for i in range(256))

# Prebuilt letter+digit pairs for the plain loop, indexed by
# letter (a-z) then run length 0..9 (0 unused).
_PAIRS = [[bytes([c]) + str(k).encode() for k in range(10)]
          for c in range(97, 123)]


def _interleave(letters, digits):
    out = bytearray(len(letters) + len(digits))
    out[::2] = letters
    out[1::2] = digits
    return out


def _finish(letters, digits, mask):
    """Interleave letters/digits, splicing real counts for the
    zero placeholders (runs of 10+). Long-run lengths are read
    back from the mask: the first index of a 9-zero stretch is
    the run start, and the next 1 byte is its end."""
    if b"\x00" not in digits:
        return _interleave(letters, digits)
    parts = []
    start = 0
    search = 0
    pos = digits.find(0)
    while pos != -1:
        if pos > start:
            parts.append(_interleave(letters[start:pos], digits[start:pos]))
        run_start = mask.find(b"\x00" * 9, search)
        run_end = mask.find(b"\x01", run_start)
        parts.append(letters[pos:pos + 1]
                     + str(run_end - run_start + 1).encode())
        search = run_end + 1
        start = pos + 1
        pos = digits.find(0, start)
    if start < len(letters):
        parts.append(_interleave(letters[start:], digits[start:]))
    return b"".join(parts)


def _encode_plain(data):
    out = bytearray()
    append = out.append
    extend = out.extend
    pairs = _PAIRS
    prev = data[0]
    cnt = 1
    cur = pairs[prev - 97]
    for c in data[1:]:
        if c == prev:
            cnt += 1
        else:
            if cnt < 10:
                extend(cur[cnt])
            else:
                append(prev)
                extend(str(cnt).encode())
            prev = c
            cnt = 1
            cur = pairs[c - 97]
    if cnt < 10:
        extend(cur[cnt])
    else:
        append(prev)
        extend(str(cnt).encode())
    return out


def _run_end_mask(data, n):
    """SWAR run-end mask. In little-endian order byte i of
    x ^ (x >> 8) is data[i] ^ data[i+1] (data[n-1] ^ 0 at the
    end), so it is nonzero exactly where a run ends. Folding
    each byte's bits down to bit 0 (masking off cross-byte
    contamination at every step) gives a 0/1 mask: as a big
    int t, the all-ones-per-byte int, and as bytes."""
    x = int.from_bytes(data, "little")
    y = x ^ (x >> 8)
    ones = int.from_bytes(b"\x01" * n, "little")
    t = (y | (y >> 4)) & (ones * 15)
    t = (t | (t >> 2)) & (ones * 3)
    t = (t | (t >> 1)) & ones
    return t, ones, t.to_bytes(n, "little")


def _encode_seg(data, n):
    """SWAR segmented scan: doubling steps (offsets 1, 2, 4, 8)
    sum the continuation bytes of each run in parallel, capped
    at 15, without crossing run boundaries. Best when runs are
    dense, where splitting the mask would create huge numbers
    of segment objects."""
    t, ones, mask = _run_end_mask(data, n)
    if b"\x00" not in mask:  # every run has length 1
        return _interleave(data, b"1" * n)
    v = ones ^ t  # 1 at continuation bytes, 0 at run ends
    h = (t << 8) & ones  # a run ended just before this byte
    for d in (1, 2, 4, 8):
        # (ones ^ h) is 0/1 per byte; multiplying by 255 expands
        # it to 0x00/0xff per byte, masking off contributions
        # that would cross a run boundary.
        v = v + ((v << (8 * d)) & ((ones ^ h) * 255))
        h = h | ((h << (8 * d)) & ones)
    letters = bytes(compress(data, mask))
    digits = bytes(compress(v.to_bytes(n, "little"), mask)).translate(_DIGIT)
    return _finish(letters, digits, mask)


def _encode_split(data, n):
    """Split the mask on run ends; segment lengths are
    run_length - 1, capped at 9. Best when runs are sparse
    (few segments) or absent (all runs of length 1)."""
    t, ones, mask = _run_end_mask(data, n)
    if b"\x00" not in mask:  # every run has length 1
        return _interleave(data, b"1" * n)
    letters = bytes(compress(data, mask))
    segs = mask.split(b"\x01")
    del segs[-1]  # trailing empty piece after the final run end
    digits = bytes(map(min, map(len, segs), repeat(9))).translate(_DIGIT)
    return _finish(letters, digits, mask)


def _sample_density(data, n):
    """Median run density over three 1 KiB windows (start,
    middle, end), used to pick an encoder for large inputs."""
    w = 1024
    dens = []
    for off in (0, n // 2, n - w):
        dens.append(_run_end_mask(data[off:off + w], w)[2].count(1))
    dens.sort()
    return dens[1] / w


def main():
    name = os.listdir("/input")[0]
    fd = os.open("/input/" + name, os.O_RDONLY)
    data = os.read(fd, 1000000).rstrip(b"\r\n")
    os.close(fd)
    n = len(data)
    if not n:
        out = b""
    elif data == data[:1] * n:  # a single run
        out = data[:1] + str(n).encode()
    elif n <= 300000:
        out = _encode_seg(data, n)
    else:
        density = _sample_density(data, n)
        if density < 0.02 or density > 0.98:
            out = _encode_split(data, n)
        elif density > 0.55:
            out = _encode_seg(data, n)
        else:
            out = _encode_plain(data)
    out += b"\n"
    fd = os.open("/output/" + name[:-3] + ".out",
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    view = memoryview(out)
    while view:
        view = view[os.write(fd, view):]
    os.fchmod(fd, 0o644)
    os.close(fd)


if __name__ == "__main__":
    main()
