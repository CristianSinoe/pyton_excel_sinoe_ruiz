# ============================================
# HOPFIELD "TALACHERO" SIN IMPORTS - CON TRAZAS VERBOSAS
# - ENTRENAMIENTO HEBB: W = SUMA(x^T x), CON DIAGONAL EN CERO
# - SOPORTA ENCODING "BIPOLAR" (-1/1) Y "BINARY" (0/1 -> -1/1)
# - FASES TIPO EXCEL (OPCIONAL)
# - DINAMICA SYNC/ASYNC, ENERGIA LYAPUNOV
# - TODO CON CICLOS Y LISTAS, SIN LIBRERIAS
# - TODOS LOS PRINTS Y COMENTARIOS EN MAYUSCULAS Y SIN ACENTOS
# ============================================

# ---------- CONFIG DE TRAZA ----------
TRACE = True  # PONER EN FALSE SI SE QUIERE SILENCIAR TRAZAS DE BUCLES/ACCIONES

def LOG(msg):
    if TRACE:
        print(str(msg).upper())

# ---------- UTILIDADES DE IMPRESION ----------
def fmt_vec(v):
    # EJ: [ 1,  1, -1, -1]
    s = "["
    for i in range(len(v)):
        # ANCHO FIJO DE 2 PARA ALINEAR
        val = v[i]
        if i < len(v) - 1:
            s += f"{val:>2d}, "
        else:
            s += f"{val:>2d}"
    s += "]"
    return s

def fmt_mat(M):
    # CADA FILA CON INDENT
    lines = []
    for i in range(len(M)):
        lines.append("  " + fmt_vec(M[i]))
    return "\n".join(lines)

def print_col(v):
    # MOSTRAR VECTOR COMO COLUMNA
    out = ""
    for i in range(len(v)):
        out += "  [" + f"{v[i]:>2d}" + "]\n"
    return out.rstrip("\n")

# ---------- PARSING Y CODIFICACION ----------
def parse_raw_vec(s):
    LOG("ENTRANDO A PARSE_RAW_VEC")
    # CONVIERTE "1,0,-1" -> [1,0,-1] (NO VALIDA VALORES)
    parts = s.split(",")
    out = []
    i = 0
    while i < len(parts):
        LOG(f"PARSE_RAW_VEC BUCLE i={i} PROCESANDO PARTE='{parts[i]}'")
        p = parts[i].strip()
        # VALIDACION MANUAL DE ENTERO
        neg = False
        if len(p) > 0 and p[0] == "-":
            neg = True
            pnum = p[1:]
        else:
            pnum = p
        if pnum == "" or not all(c.isdigit() for c in pnum):
            raise ValueError("CADA VALOR DEBE SER ENTERO (USA -1, 0 O 1).")
        n = 0
        j = 0
        while j < len(pnum):
            LOG(f"PARSE_RAW_VEC SUBBUCLE j={j} ACUMULANDO DIGITO")
            n = n * 10 + (ord(pnum[j]) - ord('0'))
            j += 1
        if neg:
            n = -n
        out.append(n)
        i += 1
    LOG("SALIENDO DE PARSE_RAW_VEC")
    return out

def validate_allowed(vec, allowed, ctx):
    LOG(f"ENTRANDO A VALIDATE_ALLOWED CONTEXTO={ctx}")
    # VERIFICA QUE TODOS LOS VALORES ESTEN EN ALLOWED
    bad = []
    i = 0
    while i < len(vec):
        LOG(f"VALIDATE_ALLOWED BUCLE i={i} VALOR={vec[i]}")
        v = vec[i]
        ok = False
        k = 0
        while k < len(allowed):
            LOG(f"VALIDATE_ALLOWED SUBBUCLE k={k} COMPARANDO CON {allowed[k]}")
            if v == allowed[k]:
                ok = True
                break
            k += 1
        if not ok:
            bad.append(v)
        i += 1
    if len(bad) > 0:
        raise ValueError(f"VALORES INVALIDOS EN {ctx}: {bad}. PERMITIDOS: {allowed}.")
    LOG("SALIENDO DE VALIDATE_ALLOWED")

def bin_to_bipolar(vec01):
    LOG("ENTRANDO A BIN_TO_BIPOLAR")
    # 0/1 -> -1/1 CON s = 2*v - 1
    out = []
    i = 0
    while i < len(vec01):
        LOG(f"BIN_TO_BIPOLAR BUCLE i={i} VALOR01={vec01[i]}")
        out.append(2 * vec01[i] - 1)
        i += 1
    LOG("SALIENDO DE BIN_TO_BIPOLAR")
    return out

def parse_vector(s, encoding, ctx):
    LOG(f"ENTRANDO A PARSE_VECTOR ENCODING={encoding} CONTEXTO={ctx}")
    # DEVUELVE SIEMPRE EN -1/1 (PARA USO INTERNO)
    raw = parse_raw_vec(s)
    if encoding == "bipolar":
        validate_allowed(raw, [-1, 1], ctx)
        LOG("SALIENDO DE PARSE_VECTOR (BIPOLAR)")
        return raw
    elif encoding == "binary":
        validate_allowed(raw, [0, 1], ctx)
        converted = bin_to_bipolar(raw)
        LOG("SALIENDO DE PARSE_VECTOR (BINARY->BIPOLAR)")
        return converted
    else:
        raise ValueError("ENCODING DEBE SER 'BIPOLAR' O 'BINARY'.")

def parse_patterns(s, encoding):
    LOG("ENTRANDO A PARSE_PATTERNS")
    # "1,1,1,0|0,0,0,1" -> LISTA DE VECTORES (-1/1)
    chunks = s.split("|")
    pats = []
    i = 0
    while i < len(chunks):
        LOG(f"PARSE_PATTERNS BUCLE i={i} CHUNK='{chunks[i]}'")
        chunk = chunks[i].strip()
        if chunk != "":
            vec = parse_vector(chunk, encoding, "--patterns")
            pats.append(vec)
        i += 1
    if len(pats) == 0:
        raise ValueError("DEBES PROPORCIONAR AL MENOS UN PATRON.")
    n = len(pats[0])
    i = 0
    while i < len(pats):
        LOG(f"PARSE_PATTERNS VERIFICANDO TAMANOS i={i}")
        if len(pats[i]) != n:
            raise ValueError("TODOS LOS PATRONES DEBEN TENER EL MISMO TAMANO.")
        i += 1
    LOG("SALIENDO DE PARSE_PATTERNS")
    return pats

# ---------- OPERACIONES DE MATRIZ Y HOPFIELD ----------
def zeros_matrix(n):
    LOG(f"ENTRANDO A ZEROS_MATRIX N={n}")
    W = []
    i = 0
    while i < n:
        LOG(f"ZEROS_MATRIX BUCLE FILA i={i}")
        fila = []
        j = 0
        while j < n:
            LOG(f"ZEROS_MATRIX SUBBUCLE COLUMNA j={j}")
            fila.append(0)
            j += 1
        W.append(fila)
        i += 1
    LOG("SALIENDO DE ZEROS_MATRIX")
    return W

def outer_product(x):
    LOG("ENTRANDO A OUTER_PRODUCT")
    n = len(x)
    M = []
    i = 0
    while i < n:
        LOG(f"OUTER_PRODUCT BUCLE FILA i={i}")
        fila = []
        j = 0
        while j < n:
            LOG(f"OUTER_PRODUCT SUBBUCLE COLUMNA j={j} M[i][j]=x[i]*x[j]")
            fila.append(x[i] * x[j])
            j += 1
        M.append(fila)
        i += 1
    LOG("SALIENDO DE OUTER_PRODUCT")
    return M

def add_matrices(A, B):
    LOG("ENTRANDO A ADD_MATRICES")
    n = len(A)
    C = []
    i = 0
    while i < n:
        LOG(f"ADD_MATRICES BUCLE FILA i={i}")
        fila = []
        j = 0
        while j < n:
            LOG(f"ADD_MATRICES SUBBUCLE COLUMNA j={j} SUMANDO A[i][j]+B[i][j]")
            fila.append(A[i][j] + B[i][j])
            j += 1
        C.append(fila)
        i += 1
    LOG("SALIENDO DE ADD_MATRICES")
    return C

def copy_matrix(W):
    LOG("ENTRANDO A COPY_MATRIX")
    # COPIA "MANUAL" (SIN DEEPCOPY)
    n = len(W)
    C = []
    i = 0
    while i < n:
        LOG(f"COPY_MATRIX BUCLE FILA i={i}")
        fila = []
        j = 0
        while j < len(W[i]):
            LOG(f"COPY_MATRIX SUBBUCLE COLUMNA j={j}")
            fila.append(W[i][j])
            j += 1
        C.append(fila)
        i += 1
    LOG("SALIENDO DE COPY_MATRIX")
    return C

def zero_diagonal(W):
    LOG("ENTRANDO A ZERO_DIAGONAL")
    i = 0
    while i < len(W):
        LOG(f"ZERO_DIAGONAL BUCLE i={i} ANULANDO W[i][i]")
        W[i][i] = 0
        i += 1
    LOG("SALIENDO DE ZERO_DIAGONAL")

def mat_vec(W, s):
    LOG("ENTRANDO A MAT_VEC")
    n = len(W)
    y = []
    i = 0
    while i < n:
        LOG(f"MAT_VEC BUCLE FILA i={i}")
        acc = 0
        j = 0
        while j < n:
            LOG(f"MAT_VEC SUBBUCLE j={j} ACUMULANDO W[i][j]*s[j]")
            acc += W[i][j] * s[j]
            j += 1
        y.append(acc)
        i += 1
    LOG("SALIENDO DE MAT_VEC")
    return y

def sign(x):
    # FUNCION SIGNO: x>=0 -> 1; x<0 -> -1
    return 1 if x >= 0 else -1

def energy(W, s):
    LOG("ENTRANDO A ENERGY")
    # E = -0.5 * SUM_{i,j} s_i W_ij s_j
    n = len(s)
    acc = 0
    i = 0
    while i < n:
        LOG(f"ENERGY BUCLE i={i}")
        j = 0
        while j < n:
            LOG(f"ENERGY SUBBUCLE j={j} ACUMULANDO s[i]*W[i][j]*s[j]")
            acc += s[i] * W[i][j] * s[j]
            j += 1
        i += 1
    E = -0.5 * (acc * 1.0)
    LOG(f"SALIENDO DE ENERGY CON E={E}")
    return E

def synchronous_update(W, s):
    LOG("ENTRANDO A SYNCHRONOUS_UPDATE")
    y = mat_vec(W, s)
    out = []
    i = 0
    while i < len(y):
        LOG(f"SYNCHRONOUS_UPDATE BUCLE i={i} APLICANDO SIGN(y[i])")
        out.append(sign(y[i]))
        i += 1
    LOG("SALIENDO DE SYNCHRONOUS_UPDATE")
    return out

def asynchronous_update(W, s):
    LOG("ENTRANDO A ASYNCHRONOUS_UPDATE")
    # ACTUALIZA EN ORDEN NATURAL 0..N-1
    out = []
    i = 0
    while i < len(s):
        out.append(s[i])
        i += 1
    i = 0
    while i < len(out):
        LOG(f"ASYNCHRONOUS_UPDATE BUCLE i={i} CALCULANDO CAMPO LOCAL")
        h = 0
        j = 0
        while j < len(out):
            LOG(f"ASYNCHRONOUS_UPDATE SUBBUCLE j={j} ACUMULANDO W[i][j]*out[j]")
            h += W[i][j] * out[j]
            j += 1
        out[i] = sign(h)
        i += 1
    LOG("SALIENDO DE ASYNCHRONOUS_UPDATE")
    return out

def recall_until_converge(W, s0, mode, max_steps, verbose):
    LOG("ENTRANDO A RECALL_UNTIL_CONVERGE")
    # DEVUELVE (s_final, pasos, energias)
    s = []
    i = 0
    while i < len(s0):
        LOG(f"RECALL COPIANDO s0 i={i}")
        s.append(s0[i])
        i += 1

    energies = []
    e0 = energy(W, s)
    energies.append(e0)
    if verbose:
        print("[0] S=" + fmt_vec(s) + f"  E={e0:.1f}".upper())

    t = 1
    while t <= max_steps:
        LOG(f"RECALL BUCLE t={t} MODE={mode}")
        if mode == "sync":
            s_next = synchronous_update(W, s)
        else:
            s_next = asynchronous_update(W, s)

        E = energy(W, s_next)
        energies.append(E)
        if verbose:
            print(("[" + str(t) + "] S=" + fmt_vec(s_next) + f"  E={E:.1f}").upper())

        # COMPARAR s_next == s
        same = True
        i = 0
        while i < len(s):
            LOG(f"RECALL COMPARANDO S VS S_NEXT i={i}")
            if s_next[i] != s[i]:
                same = False
                break
            i += 1
        if same:
            LOG("RECALL DETECTO CONVERGENCIA, SALIENDO")
            print("SALIDA: CONVERGENCIA A ESTADO ESTABLE.".upper())
            LOG("SALIENDO DE RECALL_UNTIL_CONVERGE")
            return (s_next, t, energies)

        s = s_next
        t += 1

    LOG("RECALL ALCANZO LIMITE DE PASOS SIN CONVERGER")
    print("SALIDA: LIMITE DE PASOS ALCANZADO SIN CONVERGER.".upper())
    LOG("SALIENDO DE RECALL_UNTIL_CONVERGE")
    return (s, max_steps, energies)

def train_hebb(patterns):
    LOG("ENTRANDO A TRAIN_HEBB")
    if len(patterns) == 0:
        raise ValueError("SE REQUIEREN PATRONES PARA ENTRENAR.")
    n = len(patterns[0])
    # VALIDAR TAMANOS
    i = 0
    while i < len(patterns):
        LOG(f"TRAIN_HEBB VALIDANDO TAMANO DEL PATRON i={i}")
        if len(patterns[i]) != n:
            raise ValueError("TODOS LOS PATRONES DEBEN TENER EL MISMO TAMANO.")
        i += 1

    W = zeros_matrix(n)
    i = 0
    while i < len(patterns):
        LOG(f"TRAIN_HEBB BUCLE i={i} CALCULANDO OUTER_PRODUCT Y ACUMULANDO")
        op = outer_product(patterns[i])
        W = add_matrices(W, op)
        i += 1
    zero_diagonal(W)
    LOG("SALIENDO DE TRAIN_HEBB")
    return W

# ---------- FASES TIPO EXCEL ----------
def run_phases_like_excel(patterns_internal, s0_internal, encoding,
                          patterns_original=None, s0_original=None):
    LOG("ENTRANDO A RUN_PHASES_LIKE_EXCEL")

    # MOSTRAR PATRONES
    if encoding == "binary" and patterns_original is not None:
        print("FASE 1) PATRONES ORIGINALES (0/1):")
        i = 0
        while i < len(patterns_original):
            print(("  x" + str(i+1) + " (0/1) = " + fmt_vec(patterns_original[i])).upper())
            i += 1
        print()
        print("FASE 2) PATRONES CONVERTIDOS (-1/1):")
        i = 0
        while i < len(patterns_internal):
            print(("  x" + str(i+1) + " (-1/1) = " + fmt_vec(patterns_internal[i])).upper())
            i += 1
        print()
    else:
        print("FASE 1) PATRONES DE ENTRENAMIENTO (-1/1):")
        i = 0
        while i < len(patterns_internal):
            print(("  x" + str(i+1) + " = " + fmt_vec(patterns_internal[i])).upper())
            i += 1
        print()

    print("FASE 3) TRANSPONER CADA PATRON (VISUAL, N×1):")
    i = 0
    while i < len(patterns_internal):
        print(("  x" + str(i+1) + "(COL):").upper())
        print(print_col(patterns_internal[i]).upper())
        i += 1
    print()

    # PRODUCTOS EXTERIORES
    op_mats = []
    i = 0
    while i < len(patterns_internal):
        print(("FASE " + str(4+i) + ") PRODUCTO EXTERIOR x" + str(i+1) + "^T x" + str(i+1) + " (N×N):").upper())
        op = outer_product(patterns_internal[i])
        op_mats.append(op)
        print(fmt_mat(op).upper() + "\n")
        i += 1

    # SUMA ACUMULADA
    print(("FASE " + str(4+len(patterns_internal)) + ") SUMA DE PRODUCTOS EXTERIORES (W CRUDA):").upper())
    W_raw = copy_matrix(op_mats[0])
    i = 1
    while i < len(op_mats):
        W_raw = add_matrices(W_raw, op_mats[i])
        i += 1
    print(fmt_mat(W_raw).upper() + "\n")

    # ANULAR DIAGONAL
    print(("FASE " + str(5+len(patterns_internal)) + ") ANULAR DIAGONAL W[i][i]=0:").upper())
    W = copy_matrix(W_raw)
    zero_diagonal(W)
    print(fmt_mat(W).upper() + "\n")

    # s(0)
    base = 7
    if encoding == "binary" and s0_original is not None:
        print(("FASE " + str(7+len(patterns_internal)) + ") s(0) ORIGINAL (0/1):").upper())
        print(("  s(0) (0/1) = " + fmt_vec(s0_original)).upper() + "\n")
        print(("FASE " + str(8+len(patterns_internal)) + ") s(0) CONVERTIDO (-1/1):").upper())
        print(("  s(0) (-1/1) = " + fmt_vec(s0_internal)).upper() + "\n")
        base = 8
    else:
        print(("FASE " + str(7+len(patterns_internal)) + ") s(0) (-1/1):").upper())
        print(("  s(0) = " + fmt_vec(s0_internal)).upper() + "\n")

    # CAMPO LOCAL y(0)
    print(("FASE " + str(base+len(patterns_internal)) + ") y(0) = W · s(0):").upper())
    y0 = mat_vec(W, s0_internal)
    print(("  y(0) = " + fmt_vec(y0)).upper() + "\n")

    # s(1)
    print(("FASE " + str(base+len(patterns_internal)+1) + ") s(1) = SIGN(y(0)):").upper())
    s1 = []
    i = 0
    while i < len(y0):
        s1.append(sign(y0[i]))
        i += 1
    print(("  s(1) = " + fmt_vec(s1)).upper() + "\n")

    # ENERGIA
    print(("FASE " + str(base+len(patterns_internal)+2) + ") ENERGIA DE s(1):").upper())
    E1 = energy(W, s1)
    print((f"  E(s(1)) = {E1:.1f}").upper())
    print("  A PARTIR DE AQUI CONTINUA LA DINAMICA PASO A PASO.\n".upper())

    LOG("SALIENDO DE RUN_PHASES_LIKE_EXCEL")
    return W, s1

# ---------- PROGRAMA PRINCIPAL (INTERACTIVO) ----------
def main():
    LOG("ENTRANDO A MAIN")
    print("=== HOPFIELD ===")
    print("ENCODING? (BIPOLAR=-1/1, BINARY=0/1) [BIPOLAR/BINARY]:")
    encoding = input().strip().lower()
    if encoding != "bipolar" and encoding != "binary":
        print("USANDO 'BIPOLAR' POR DEFECTO.".upper())
        encoding = "bipolar"

    print("INGRESA PATRONES SEPARADOS POR '|'.")
    print("EJEMPLOS:")
    print("  BIPOLAR:  1,1,1,-1|-1,-1,-1,1")
    print("  BINARY:   1,1,1,0|0,0,0,1")
    patterns_str = input().strip()

    print("INGRESA S(0) (MISMO TAMANO QUE CADA PATRON).")
    print("EJEMPLOS:")
    print("  BIPOLAR:  1,1,-1,-1")
    print("  BINARY:   1,1,0,0")
    probe_str = input().strip()

    print("MODO DE ACTUALIZACION? [SYNC/ASYNC]:")
    mode = input().strip().lower()
    if mode != "sync" and mode != "async":
        print("USANDO 'SYNC' POR DEFECTO.".upper())
        mode = "sync"

    print("CUANTOS PASOS MAXIMO? (EJ. 10):")
    steps_str = input().strip()
    if steps_str == "" or not all(c.isdigit() for c in steps_str):
        steps = 10
    else:
        # CONVERTIR A INT "A MANO"
        steps = 0
        i = 0
        while i < len(steps_str):
            LOG(f"MAIN CONVIRTIENDO PASOS j={i}")
            steps = steps * 10 + (ord(steps_str[i]) - ord('0'))
            i += 1

    print("¿IMPRIMIR FASES TIPO EXCEL? [S/N]:".upper())
    phases = input().strip().lower()
    phases12 = (phases == "s" or phases == "si" or phases == "sí" or phases == "si")

    # GUARDAR ORIGINALES SI BINARY (SOLO PARA DEMO IMPRESA)
    patterns_original = None
    s0_original = None
    if encoding == "binary":
        parts = patterns_str.split("|")
        patterns_original = []
        i = 0
        while i < len(parts):
            LOG(f"MAIN GUARDANDO PATRON ORIGINAL i={i}")
            patterns_original.append(parse_raw_vec(parts[i]))
            i += 1
        s0_original = parse_raw_vec(probe_str)

    # CONVERTIR A INTERNO (-1/1)
    patterns = parse_patterns(patterns_str, encoding)
    s0 = parse_vector(probe_str, encoding, "--probe")

    # VALIDACION DE TAMANO
    n = len(patterns[0])
    if len(s0) != n:
        raise ValueError("EL PATRON S(0) DEBE TENER TAMANO " + str(n) + ".")

    if phases12:
        W, s1 = run_phases_like_excel(
            patterns_internal=patterns,
            s0_internal=s0,
            encoding=encoding,
            patterns_original=patterns_original,
            s0_original=s0_original
        )
        print("[DINAMICA] CONTINUACION DESDE S(1):\n".upper())
        s_final, steps_used, energies = recall_until_converge(
            W, s1, mode, steps, True
        )

        # RESUMEN CON DESCRIPCION DE RESULTADOS
        print("\n=== RESUMEN ===")
        print(("PATRONES ALMACENADOS (INTERNO -1/1): " + str(patterns)).upper())
        print(("PATRON INICIAL S(0) (INTERNO -1/1):  " + str(s0)).upper())
        print(("ESTADO TRAS FASES S(1):              " + str(s1)).upper())
        print(("PATRON FINAL:                         " + str(s_final)).upper())
        print(("PASOS USADOS:                         " + str(steps_used)).upper())
        print("\nDESCRIPCION DE RESULTADOS:".upper())
        print("- W: MATRIZ DE PESOS APRENDIDA CON HEBB; CAPACIDAD DE ALMACENAJE DE PATRONES.".upper())
        print("- S(0): ESTADO INICIAL DE LA RED; PUNTO DE PARTIDA PARA LA DINAMICA.".upper())
        print("- S(T): ESTADO EN CADA PASO; EVOLUCION HACIA UN ATRACTOR (MEMORIA).".upper())
        print("- PATRON FINAL: ESTADO ESTABLE ALCANZADO (ATRACCION) O ULTIMO ESTADO SI NO CONVERGE.".upper())
        print("- ENERGIA: FUNCION LYAPUNOV QUE DECRECE (O NO AUMENTA) HASTA ESTABILIZAR.".upper())
        LOG("SALIENDO DE MAIN")
        return

    # SIN FASES: ENTRENAR Y CORRER DIRECTO
    W = train_hebb(patterns)
    s_final, steps_used, energies = recall_until_converge(
        W, s0, mode, steps, True
    )

    print("\n=== RESUMEN ===")
    print(("PATRONES ALMACENADOS (INTERNO -1/1): " + str(patterns)).upper())
    print(("PATRON INICIAL (INTERNO -1/1):       " + str(s0)).upper())
    print(("PATRON FINAL:                         " + str(s_final)).upper())
    print(("PASOS USADOS:                         " + str(steps_used)).upper())
    print("\nDESCRIPCION DE RESULTADOS:".upper())
    print("- W: MATRIZ DE PESOS APRENDIDA CON HEBB; CAPACIDAD DE ALMACENAJE DE PATRONES.".upper())
    print("- S(0): ESTADO INICIAL DE LA RED; PUNTO DE PARTIDA PARA LA DINAMICA.".upper())
    print("- S(T): ESTADO EN CADA PASO; EVOLUCION HACIA UN ATRACTOR (MEMORIA).".upper())
    print("- PATRON FINAL: ESTADO ESTABLE ALCANZADO (ATRACCION) O ULTIMO ESTADO SI NO CONVERGE.".upper())
    print("- ENERGIA: FUNCION LYAPUNOV QUE DECRECE (O NO AUMENTA) HASTA ESTABILIZAR.".upper())
    LOG("SALIENDO DE MAIN")

# PUNTO DE ENTRADA
if __name__ == "__main__":
    main()
