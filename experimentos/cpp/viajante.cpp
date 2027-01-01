// E16: aplica programas de PG a una ruta del problema del viajante.
//
// Un programa son dos árboles: ADF_ciudad, que se usa una vez por ciudad, y AJUSTE, al final.
// Cada árbol llega en prefijo, como una lista de enteros: el número de la pieza y, si es una
// constante, su valor. La definición de cada pieza está en experimentos/viajante.py, escrita de
// forma lenta y directa. Las pruebas comparan las dos versiones.
//
// Las distancias son enteras, así que no hay redondeos.

#include <cstdint>
#include <limits>
#include <utility>
#include <vector>

namespace {

enum Pieza : int32_t {
    RUTA, DOS_OPT, DOS_OPT_TOLERANTE, MEJOR_DOS_OPT, INTERCAMBIAR, INSERTAR,  // devuelven la ruta
    CIUDAD, OTRA_CIUDAD, SIGUIENTE, ANTERIOR, CERCANA, TRAMO_LARGO,           // devuelven una ciudad
    LUGAR, MAS                                                               // devuelven un lugar
};

constexpr int64_t NADA = std::numeric_limits<int64_t>::max();

struct Ruta {
    const int32_t n;
    const int32_t *const d;         // n × n
    const int32_t *const cercanas;  // n × (n − 1): de la más cercana a la más lejana
    std::vector<int32_t> orden, lugar;
    int64_t largo = 0, movimientos = 0, limite = NADA, cambios = 0;

    Ruta(int32_t n, const int32_t *d, const int32_t *cercanas, const int32_t *inicio)
        : n(n), d(d), cercanas(cercanas), orden(inicio, inicio + n), lugar(n) {
        for (int32_t i = 0; i < n; ++i) {
            lugar[orden[i]] = i;
            largo += dist(orden[i], orden[i + 1 == n ? 0 : i + 1]);
        }
    }

    int64_t dist(int32_t a, int32_t b) const { return d[a * n + b]; }
    int32_t sig(int32_t c) const { return orden[lugar[c] + 1 == n ? 0 : lugar[c] + 1]; }
    int32_t ant(int32_t c) const { return orden[lugar[c] == 0 ? n - 1 : lugar[c] - 1]; }

    // Cuenta un movimiento. Es falso si ya no quedan.
    bool gastar() { return movimientos < limite && ++movimientos; }

    // --- Cuánto cambia el largo. NADA si el cambio deja la misma ruta. ---
    int64_t dos_opt(int32_t a, int32_t b) const {
        const int32_t a2 = sig(a), b2 = sig(b);
        if (a == b || a2 == b || b2 == a) return NADA;
        return dist(a, b) + dist(a2, b2) - dist(a, a2) - dist(b, b2);
    }
    int64_t intercambiar(int32_t a, int32_t b) const {
        if (a == b) return NADA;
        const int32_t pa = ant(a), na = sig(a), pb = ant(b), nb = sig(b);
        if (na == b) return dist(pa, b) + dist(a, nb) - dist(pa, a) - dist(b, nb);
        if (nb == a) return dist(pb, a) + dist(b, na) - dist(pb, b) - dist(a, na);
        return dist(pa, b) + dist(b, na) + dist(pb, a) + dist(a, nb)
             - dist(pa, a) - dist(a, na) - dist(pb, b) - dist(b, nb);
    }
    int64_t insertar(int32_t a, int32_t b) const {
        const int32_t pa = ant(a), na = sig(a), nb = sig(b);
        if (a == b || nb == a) return NADA;
        return dist(pa, na) + dist(b, a) + dist(a, nb) - dist(pa, a) - dist(a, na) - dist(b, nb);
    }

    // --- Hacer el cambio ---
    void poner(int32_t i, int32_t c) { orden[i] = c, lugar[c] = i; }
    void hacer_dos_opt(int32_t a, int32_t b, int64_t dif) {
        int32_t i = lugar[a], j = lugar[b];
        if (i > j) std::swap(i, j);
        for (++i; i < j; ++i, --j) {
            const int32_t x = orden[i], y = orden[j];
            poner(i, y), poner(j, x);
        }
        largo += dif, ++cambios;
    }
    void hacer_intercambiar(int32_t a, int32_t b, int64_t dif) {
        const int32_t i = lugar[a], j = lugar[b];
        poner(i, b), poner(j, a);
        largo += dif, ++cambios;
    }
    void hacer_insertar(int32_t a, int32_t b, int64_t dif) {
        int32_t i = lugar[a];
        const int32_t j = lugar[b];
        if (i < j) {
            for (; i < j; ++i) poner(i, orden[i + 1]);
            poner(j, a);
        } else {
            for (; i > j + 1; --i) poner(i, orden[i - 1]);
            poner(j + 1, a);
        }
        largo += dif, ++cambios;
    }
};

// Lee un árbol, lo calcula y deja ``p`` en lo que sigue. De los árboles que devuelven
// la ruta importa lo que le hacen, no el valor.
int32_t calcular(const int32_t *&p, Ruta &r, int32_t ciudad) {
    const int32_t pieza = *p++;
    switch (pieza) {
    case RUTA: return 0;
    case CIUDAD: return ciudad;
    case OTRA_CIUDAD: return *p++;
    case LUGAR: return *p++;
    case MAS: return calcular(p, r, ciudad) + 1;
    case CERCANA: {
        const int32_t c = calcular(p, r, ciudad), k = calcular(p, r, ciudad);
        return r.cercanas[c * (r.n - 1) + (k - 1) % (r.n - 1)];
    }
    case SIGUIENTE: calcular(p, r, ciudad); return r.sig(calcular(p, r, ciudad));
    case ANTERIOR: calcular(p, r, ciudad); return r.ant(calcular(p, r, ciudad));
    case TRAMO_LARGO: {
        calcular(p, r, ciudad);
        int32_t mejor = r.orden[0];
        int64_t largo = -1;
        for (int32_t i = 0; i < r.n; ++i) {
            const int64_t x = r.dist(r.orden[i], r.orden[i + 1 == r.n ? 0 : i + 1]);
            if (x > largo) largo = x, mejor = r.orden[i];
        }
        return mejor;
    }
    case MEJOR_DOS_OPT: {
        calcular(p, r, ciudad);
        const int32_t a = calcular(p, r, ciudad);
        int64_t mejor = 0;
        int32_t con = -1;
        for (int32_t b = 0; b < r.n; ++b) {
            const int64_t dif = r.dos_opt(a, b);
            if (dif != NADA && r.gastar() && dif < mejor) mejor = dif, con = b;
        }
        if (con >= 0) r.hacer_dos_opt(a, con, mejor);
        return 0;
    }
    default: break;
    }
    calcular(p, r, ciudad);
    const int32_t a = calcular(p, r, ciudad), b = calcular(p, r, ciudad);
    const int64_t dif = pieza == INTERCAMBIAR ? r.intercambiar(a, b) : pieza == INSERTAR ? r.insertar(a, b) : r.dos_opt(a, b);
    if (dif == NADA || !r.gastar()) return 0;
    if (pieza == DOS_OPT_TOLERANTE ? 1000 * dif >= 3 * r.largo : dif >= 0) return 0;
    if (pieza == INTERCAMBIAR) r.hacer_intercambiar(a, b, dif);
    else if (pieza == INSERTAR) r.hacer_insertar(a, b, dif);
    else r.hacer_dos_opt(a, b, dif);
    return 0;
}

// splitmix64: números al azar iguales en cualquier compilador.
struct Azar {
    uint64_t x;
    uint64_t operator()() {
        uint64_t z = (x += 0x9e3779b97f4a7c15ULL);
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        return z ^ (z >> 31);
    }
    int32_t menor_que(int32_t n) { return static_cast<int32_t>(((*this)() >> 32) * n >> 32); }
};

}  // namespace

extern "C" {

// Aplica el programa a ``inicio`` y devuelve el largo de la ruta que deja en ``final``.
// Con ``limite`` ≥ 0 lo repite hasta hacer ese número de movimientos; si no hace ninguno, para.
int64_t aplicar(int32_t n, const int32_t *d, const int32_t *cercanas, const int32_t *adf, const int32_t *ajuste,
                const int32_t *inicio, int64_t limite, int32_t *final, int64_t *movimientos) {
    Ruta r(n, d, cercanas, inicio);
    if (limite >= 0) r.limite = limite;
    while (r.movimientos < r.limite) {
        const int64_t antes = r.movimientos, cambios = r.cambios;
        for (int32_t c = 0; c < n; ++c) {
            const int32_t *p = adf;
            calcular(p, r, c);
        }
        const int32_t *p = ajuste;
        calcular(p, r, 0);  // AJUSTE no usa la ciudad
        if (limite < 0 || r.movimientos == antes) break;
        if (r.cambios == cambios) r.movimientos = r.limite;  // las vueltas que faltan se repiten igual
    }
    for (int32_t i = 0; i < n; ++i) final[i] = r.orden[i];
    *movimientos = r.movimientos;
    return r.largo;
}

// Movimientos sueltos: un cambio al azar tras otro, solo si acorta la ruta. ``final`` y el largo
// son los de la ruta después de ``cuantos`` movimientos.
int64_t sueltos(int32_t n, const int32_t *d, const int32_t *cercanas, const int32_t *inicio, int64_t cuantos,
                uint64_t semilla, int32_t *final) {
    Ruta r(n, d, cercanas, inicio);
    Azar azar{semilla};
    const int64_t revisar_cada = 20LL * n * n;
    int64_t sin_cambio = 0;
    while (r.movimientos < cuantos) {
        const int32_t tipo = azar.menor_que(3), a = azar.menor_que(n), b = azar.menor_que(n);
        const int64_t dif = tipo == 0 ? r.dos_opt(a, b) : tipo == 1 ? r.intercambiar(a, b) : r.insertar(a, b);
        if (dif == NADA) continue;
        ++r.movimientos;
        if (dif < 0) {
            if (tipo == 0) r.hacer_dos_opt(a, b, dif);
            else if (tipo == 1) r.hacer_intercambiar(a, b, dif);
            else r.hacer_insertar(a, b, dif);
            sin_cambio = 0;
        } else if (++sin_cambio % revisar_cada == 0) {  // si ningún cambio acorta la ruta, lo que falta no hace nada
            bool queda = false;
            for (int32_t x = 0; x < n && !queda; ++x)
                for (int32_t y = 0; y < n && !queda; ++y)
                    queda = r.dos_opt(x, y) < 0 || r.intercambiar(x, y) < 0 || r.insertar(x, y) < 0;
            if (!queda) break;
        }
    }
    for (int32_t i = 0; i < n; ++i) final[i] = r.orden[i];
    return r.largo;
}

}
