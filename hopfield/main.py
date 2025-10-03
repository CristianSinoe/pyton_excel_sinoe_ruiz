def fmt_vec(v):
    s = "["
    for i in range(len(v)):
        val = v[i]
        if i < len(v) - 1:
            s += f"{val:>2d}, "
        else:
            s += f"{val:>2d}"
    s += "]"
    return s

def fmt_mat(M):
    lines = []
    for i in range(len(M)):
        lines.append("  " + fmt_vec(M[i]))
    return "\n".join(lines)

def print_col(v):
    out = ""
    for i in range(len(v)):
        out += "  [" + f"{v[i]:>2d}" + "]\n"
    return out.rstrip("\n")

def parse_raw_vec(s):
    parts = s.split(",")
    out = []
    for p in parts:
        p = p.strip()
        neg = False
        if len(p) > 0 and p[0] == "-":
            neg = True
            pnum = p[1:]
        else:
            pnum = p
        if pnum == "" or not all(c.isdigit() for c in pnum):
            raise ValueError("Cada valor debe ser entero (usa -1, 0 o 1).")
        n = 0
        for c in pnum:
            n = n * 10 + (ord(c) - ord("0"))
        if neg:
            n = -n
        out.append(n)
    return out

def validate_allowed(vec, allowed, ctx):
    bad = []
    for v in vec:
        if v not in allowed:
            bad.append(v)
    if len(bad) > 0:
        raise ValueError(f"Valores inválidos en {ctx}: {bad}. Permitidos: {allowed}.")

def bin_to_bipolar(vec01):
    return [2 * v - 1 for v in vec01]

def parse_vector(s, encoding, ctx):
    raw = parse_raw_vec(s)
    if encoding == "bipolar":
        validate_allowed(raw, [-1, 1], ctx)
        return raw
    elif encoding == "binary":
        validate_allowed(raw, [0, 1], ctx)
        return bin_to_bipolar(raw)
    else:
        raise ValueError("encoding inválido")

def zeros_matrix(n):
    return [[0 for _ in range(n)] for _ in range(n)]

def outer_product(x):
    n = len(x)
    return [[x[i] * x[j] for j in range(n)] for i in range(n)]

def add_matrices(A, B):
    n = len(A)
    return [[A[i][j] + B[i][j] for j in range(n)] for i in range(n)]

def copy_matrix(W):
    return [row[:] for row in W]

def zero_diagonal(W):
    for i in range(len(W)):
        W[i][i] = 0

def mat_vec(W, s):
    n = len(W)
    y = []
    for i in range(n):
        acc = 0
        for j in range(n):
            acc += W[i][j] * s[j]
        y.append(acc)
    return y

def sign(x):
    return 1 if x >= 0 else -1

def energy(W, s):
    n = len(s)
    acc = 0
    for i in range(n):
        for j in range(n):
            acc += s[i] * W[i][j] * s[j]
    return -0.5 * (acc * 1.0)

def synchronous_update(W, s):
    y = mat_vec(W, s)
    return [sign(v) for v in y]

def asynchronous_update(W, s):
    out = s[:]
    for i in range(len(out)):
        h = 0
        for j in range(len(out)):
            h += W[i][j] * out[j]
        out[i] = sign(h)
    return out

def recall_until_converge(W, s0, mode, max_steps):
    s = s0[:]
    energies = [energy(W, s)]
    t = 1
    while t <= max_steps:
        s_next = synchronous_update(W, s) if mode == "sync" else asynchronous_update(W, s)
        E = energy(W, s_next)
        energies.append(E)
        if s_next == s:
            return s_next, t, energies, True
        s = s_next
        t += 1
    return s, max_steps, energies, False

def train_hebb(patterns):
    if len(patterns) == 0:
        raise ValueError("Se requieren patrones para entrenar.")
    n = len(patterns[0])
    for p in patterns:
        if len(p) != n:
            raise ValueError("Todos los patrones deben tener el mismo tamaño.")
    W = zeros_matrix(n)
    for p in patterns:
        W = add_matrices(W, outer_product(p))
    zero_diagonal(W)
    return W

PRESET_PATTERNS_01 = [
    [1,1,1,1],
    [1,0,1,0],
    [0,1,0,1],
    [1,1,0,0],
    [0,0,1,1],
    [1,0,0,1],
    [0,1,1,0],
    [1,1,1,0],
    [0,0,0,1],
    [1,0,0,0],
]

def main():
    print("=== HOPFIELD — MODO SIMPLIFICADO ===")
    encoding = "binary"
    patterns_bin = PRESET_PATTERNS_01
    n = len(patterns_bin[0])
    for p in patterns_bin:
        if len(p) != n:
            raise ValueError("Patrones precargados con tamaños distintos.")
    patterns = [bin_to_bipolar(p) for p in patterns_bin]
    print(f"PATRONES PRECARGADOS: {len(patterns)}  |  TAMAÑO: {n}")
    print("INGRESA s(0) EN 0/1, SEPARADO POR COMAS:")
    s0_bin = parse_vector(input().strip(), "binary", "--probe")
    if len(s0_bin) != n:
        raise ValueError(f"s(0) debe tener tamaño {n}.")
    s0 = s0_bin
    W = train_hebb(patterns)
    print("\nFASE 1) s(0) (-1/1):")
    print("  s(0) = " + fmt_vec(s0))
    y0 = mat_vec(W, s0)
    print("\nFASE 2) y(0) = W · s(0):")
    print("  y(0) = " + fmt_vec(y0))
    s1 = [sign(v) for v in y0]
    print("\nFASE 3) s(1) = sign(y(0)):")
    print("  s(1) = " + fmt_vec(s1))
    E1 = energy(W, s1)
    print("\nFASE 4) Energía de s(1):")
    print(f"  E(s(1)) = {E1:.1f}")
    mode = "async"
    max_steps = 15
    s_final, steps_used, energies, converged = recall_until_converge(W, s1, mode, max_steps)
    print("\n=== RESULTADO ===")
    print("PATRÓN FINAL: " + fmt_vec(s_final))
    print(f"ITERACIONES USADAS: {steps_used}")
    print("CONVERGENCIA: " + ("SI" if converged else "NO"))

if __name__ == "__main__":
    main()
