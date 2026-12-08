"""A small QR code encoder (byte mode, versions 1 to 6), with no dependencies.

The enclosure script uses it to put the setup Wi-Fi QR code on the back plate.
It follows the QR code standard (ISO/IEC 18004) the way Project Nayuki's
qrcodegen does, cut down to what a short string needs.

    rows = qr.encode("WIFI:T:nopass;S:BirdBox-Setup;;", "L")
    # rows[r][c] is True for a dark module, row 0 at the top, no quiet zone
"""

# Per version 1-6 and level: (EC codewords per block, [(blocks, data codewords), ...])
_BLOCKS = {
    1: {"L": (7, [(1, 19)]), "M": (10, [(1, 16)]), "Q": (13, [(1, 13)]), "H": (17, [(1, 9)])},
    2: {"L": (10, [(1, 34)]), "M": (16, [(1, 28)]), "Q": (22, [(1, 22)]), "H": (28, [(1, 16)])},
    3: {"L": (15, [(1, 55)]), "M": (26, [(1, 44)]), "Q": (18, [(2, 17)]), "H": (22, [(2, 13)])},
    4: {"L": (20, [(1, 80)]), "M": (18, [(2, 32)]), "Q": (26, [(2, 24)]), "H": (16, [(4, 9)])},
    5: {"L": (26, [(1, 108)]), "M": (24, [(2, 43)]), "Q": (18, [(2, 15), (2, 16)]),
        "H": (22, [(2, 11), (2, 12)])},
    6: {"L": (18, [(2, 68)]), "M": (16, [(4, 27)]), "Q": (24, [(4, 19)]), "H": (28, [(4, 15)])},
}
_ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34]}
_FORMAT = {"L": 1, "M": 0, "Q": 3, "H": 2}


def _gf_mul(x, y):
    z = 0
    for i in reversed(range(8)):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z


def _rs_divisor(degree):
    result = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(degree):
            result[j] = _gf_mul(result[j], root)
            if j + 1 < degree:
                result[j] ^= result[j + 1]
        root = _gf_mul(root, 2)
    return result


def _rs_remainder(data, divisor):
    result = [0] * len(divisor)
    for b in data:
        factor = b ^ result.pop(0)
        result.append(0)
        for i, c in enumerate(divisor):
            result[i] ^= _gf_mul(c, factor)
    return result


def _codewords(data, version, level):
    ec_len, groups = _BLOCKS[version][level]
    capacity = sum(n * k for n, k in groups)
    bits = [0, 1, 0, 0] + [(len(data) >> i) & 1 for i in reversed(range(8))]
    for b in data:
        bits += [(b >> i) & 1 for i in reversed(range(8))]
    bits += [0] * min(4, capacity * 8 - len(bits))
    bits += [0] * (-len(bits) % 8)
    words = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(words) < capacity:
        words.append(pad)
        pad ^= 0xEC ^ 0x11

    blocks, pos = [], 0
    divisor = _rs_divisor(ec_len)
    for n, k in groups:
        for _ in range(n):
            blocks.append((words[pos:pos + k], _rs_remainder(words[pos:pos + k], divisor)))
            pos += k
    out = []
    for i in range(max(len(d) for d, _ in blocks)):
        out += [d[i] for d, _ in blocks if i < len(d)]
    for i in range(ec_len):
        out += [e[i] for _, e in blocks]
    return out


_MASKS = [
    lambda x, y: (x + y) % 2 == 0,
    lambda x, y: y % 2 == 0,
    lambda x, y: x % 3 == 0,
    lambda x, y: (x + y) % 3 == 0,
    lambda x, y: (x // 3 + y // 2) % 2 == 0,
    lambda x, y: x * y % 2 + x * y % 3 == 0,
    lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
    lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
]


def _build(words, version, level, mask):
    size = version * 4 + 17
    dark = [[False] * size for _ in range(size)]
    fixed = [[False] * size for _ in range(size)]

    def put(x, y, d):
        dark[y][x] = d
        fixed[y][x] = True

    for i in range(size):
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x, y = cx + dx, cy + dy
                if 0 <= x < size and 0 <= y < size:
                    put(x, y, max(abs(dx), abs(dy)) not in (2, 4))
    a = _ALIGN[version]
    for i, ax in enumerate(a):
        for j, ay in enumerate(a):
            if (i, j) in ((0, 0), (0, len(a) - 1), (len(a) - 1, 0)):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    put(ax + dx, ay + dy, max(abs(dx), abs(dy)) != 1)

    fmt = _FORMAT[level] << 3 | mask
    rem = fmt
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    fbits = (fmt << 10 | rem) ^ 0x5412
    bit = lambda i: (fbits >> i) & 1 == 1
    for i in range(6):
        put(8, i, bit(i))
    put(8, 7, bit(6))
    put(8, 8, bit(7))
    put(7, 8, bit(8))
    for i in range(9, 15):
        put(14 - i, 8, bit(i))
    for i in range(8):
        put(size - 1 - i, 8, bit(i))
    for i in range(8, 15):
        put(8, size - 15 + i, bit(i))
    put(8, size - 8, True)

    i, total = 0, len(words) * 8
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        for vert in range(size):
            for j in range(2):
                x = right - j
                y = size - 1 - vert if ((right + 1) & 2) == 0 else vert
                if not fixed[y][x] and i < total:
                    dark[y][x] = (words[i >> 3] >> (7 - (i & 7))) & 1 == 1
                    i += 1
        right -= 2

    m = _MASKS[mask]
    for y in range(size):
        for x in range(size):
            if not fixed[y][x] and m(x, y):
                dark[y][x] = not dark[y][x]
    return dark


def _penalty(dark):
    """The standard's rules 1, 2 and 4 (runs, 2 x 2 blocks, balance)."""
    size, score = len(dark), 0
    for lines in (dark, list(zip(*dark))):
        for line in lines:
            run = 1
            for a, b in zip(line, line[1:]):
                if a == b:
                    run += 1
                else:
                    score += run - 2 if run >= 5 else 0
                    run = 1
            score += run - 2 if run >= 5 else 0
    for y in range(size - 1):
        for x in range(size - 1):
            if dark[y][x] == dark[y][x + 1] == dark[y + 1][x] == dark[y + 1][x + 1]:
                score += 3
    n = sum(map(sum, dark))
    score += abs(n * 20 - size * size * 10) // (size * size) * 10
    return score


def encode(text, level="H"):
    """The smallest QR code for text at error correction level L, M, Q or H."""
    data = text.encode("utf-8")
    for version in range(1, 7):
        ec_len, groups = _BLOCKS[version][level]
        if 12 + 8 * len(data) <= 8 * sum(n * k for n, k in groups):
            break
    else:
        raise ValueError(f"{text!r} is too long for a version 1-6 QR code at level {level}")
    words = _codewords(data, version, level)
    return min((_build(words, version, level, m) for m in range(8)), key=_penalty)


if __name__ == "__main__":
    import sys
    for row in encode(sys.argv[1] if len(sys.argv) > 1 else "HELLO", "L"):
        print("".join("##" if d else "  " for d in row))
