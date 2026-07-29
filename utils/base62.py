DIGITS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def encode(n: int) -> str:
    if n == 0:
        return DIGITS[0]
    base = 62
    out = []
    while n > 0:
        n, rem = divmod(n, base)
        out.append(DIGITS[rem])
    return ''.join(reversed(out))
