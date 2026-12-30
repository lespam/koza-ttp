// Versión rápida del recocido por turnos, para torneos compactos.
//
// Es la misma búsqueda que ``recocido`` en programa_genetico/motor_turnos.py,
// para el caso en que todos los equipos juegan en todos los turnos y cada serie
// ocupa un turno (los torneos públicos de Moody, 2010, y las temporadas reales
// de esta carpeta). Aquí un movimiento solo recalcula los viajes que cambian.
//
// Diferencias con la versión en Python:
// - el torneo fija quién recibe cada serie, así que la localía siempre se
//   invierte en dos series de la misma pareja, nunca en una sola;
// - el número de seguidas se cuenta en series, no en juegos.
//
// Uso:  recocido [hilos] < corridas
// Cada renglón de la entrada es una corrida, con pares clave=valor:
//   torneo=ARCHIVO semilla=1 pasos=1000000 castigo=5000
//   movimientos=0.42,0.105,0.175,0.3   (Kempe, turnos, sede, equipos; suman 1)
//   nodos=EXPR;EXPR;EXPR;EXPR          (en lugar de movimientos: una prioridad por movimiento)
//   salida=ARCHIVO                     (opcional: guarda la solución)
//   muestra=ARCHIVO cada=100           (opcional: anota uno de cada 100 cambios medidos)
//   regla=geometrica 1500 200          (siempre al final del renglón)
// Reglas de aceptación:
//   geometrica T0 T1     la temperatura baja de T0 a T1
//   fija T               temperatura constante; con T = 0 solo acepta si no empeora
//   arbol EXPRESIÓN      regla de PG en notación postfija
// Estructura fija con nodos: en cada paso se sortea una opción de cada uno de los
// cuatro movimientos. El programa de cada nodo calcula la prioridad de su opción
// con las terminales avance, exito, separacion, lejos y series. Una ruleta elige
// según las prioridades. Las piezas de cada expresión se separan con comas.
// La salida es un renglón por corrida, también con pares clave=valor.

#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <mutex>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#if defined(__unix__) || defined(__APPLE__)
#include <time.h>
#endif

using Bits = std::uint64_t;  // un bit por turno

constexpr int MAX_EQUIPOS = 40;
constexpr int MAX_TURNOS = 62;  // los turnos van de 1 a T; 0 y T + 1 son "en casa"
constexpr int PUNTOS_CURVA = 20;

// ---------------------------------------------------------------------------
// Números al azar: xoshiro256** (Blackman y Vigna), con semilla por splitmix64
// ---------------------------------------------------------------------------
class Azar {
public:
    explicit Azar(std::uint64_t semilla) {
        for (auto& x : s) {
            std::uint64_t z = (semilla += 0x9e3779b97f4a7c15ULL);
            z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
            z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
            x = z ^ (z >> 31);
        }
    }
    double uniforme() { return static_cast<double>(siguiente() >> 11) * 0x1.0p-53; }
    int entero(int n) { return static_cast<int>(((siguiente() >> 32) * static_cast<std::uint64_t>(n)) >> 32); }

private:
    std::uint64_t s[4];
    std::uint64_t siguiente() {
        const std::uint64_t r = std::rotl(s[1] * 5, 7) * 9, t = s[1] << 17;
        s[2] ^= s[0];
        s[3] ^= s[1];
        s[1] ^= s[2];
        s[0] ^= s[3];
        s[2] ^= t;
        s[3] = std::rotl(s[3], 45);
        return r;
    }
};

// ---------------------------------------------------------------------------
// Torneo y calendario
// ---------------------------------------------------------------------------
struct Calendario {
    std::uint8_t rival[MAX_EQUIPOS][MAX_TURNOS + 2];
    std::uint8_t sede[MAX_EQUIPOS][MAX_TURNOS + 2];  // equipo que recibe: él mismo o su rival
    Bits casa[MAX_EQUIPOS];  // bit t encendido: el equipo juega en casa en el turno t

    void actualizar_sede(int e, int t) {
        sede[e][t] = casa[e] >> t & 1 ? static_cast<std::uint8_t>(e) : rival[e][t];
    }
};

struct Torneo {
    int n = 0, T = 0, max_seguidas = 0;
    double distancia[MAX_EQUIPOS][MAX_EQUIPOS];
    Calendario inicio;
};

// Archivo: n, T y máximo de seguidas; la matriz de distancias; y un renglón
// "local visita turno" por serie, con los turnos desde 0.
Torneo leer_torneo(const std::string& ruta) {
    std::ifstream f(ruta);
    Torneo g;
    f >> g.n >> g.T >> g.max_seguidas;
    if (!f || g.n < 2 || g.n > MAX_EQUIPOS || g.T < 1 || g.T > MAX_TURNOS)
        throw std::runtime_error("no se pudo leer " + ruta);
    for (int i = 0; i < g.n; i++)
        for (int j = 0; j < g.n; j++) f >> g.distancia[i][j];
    for (int e = 0; e < g.n; e++) {
        g.inicio.casa[e] = Bits{1} | Bits{1} << (g.T + 1);
        g.inicio.rival[e][0] = 254;  // valores que nunca se repiten
        g.inicio.rival[e][g.T + 1] = 255;
        for (int t = 1; t <= g.T; t++) g.inicio.rival[e][t] = 253;
    }
    for (int k = 0; k < g.n / 2 * g.T; k++) {
        int local, visita, turno;
        f >> local >> visita >> turno;
        const int t = turno + 1;
        if (!f || g.inicio.rival[local][t] != 253 || g.inicio.rival[visita][t] != 253)
            throw std::runtime_error("calendario inicial con choques en " + ruta);
        g.inicio.rival[local][t] = static_cast<std::uint8_t>(visita);
        g.inicio.rival[visita][t] = static_cast<std::uint8_t>(local);
        g.inicio.casa[local] |= Bits{1} << t;
    }
    for (int e = 0; e < g.n; e++)
        for (int t = 0; t <= g.T + 1; t++) g.inicio.actualizar_sede(e, t);
    return g;
}

// ---------------------------------------------------------------------------
// Programa de PG en notación postfija
// ---------------------------------------------------------------------------
class Programa {
public:
    Programa() = default;
    // Las terminales se leen de un arreglo, en el orden de ``terminales``.
    Programa(std::istream& s, const std::vector<std::string>& terminales) {
        static const std::map<std::string, Operacion> nombres = {
            {"suma", SUMA}, {"resta", RESTA}, {"por", POR}, {"entre", ENTRE},
            {"minimo", MINIMO}, {"maximo", MAXIMO}, {"decae", DECAE}};
        int altura = 0;
        for (std::string pieza; s >> pieza;) {
            const auto variable = std::find(terminales.begin(), terminales.end(), pieza);
            const auto funcion = nombres.find(pieza);
            if (variable != terminales.end())
                pasos.push_back({VARIABLE, static_cast<int>(variable - terminales.begin()), 0.0});
            else if (funcion != nombres.end())
                pasos.push_back({funcion->second, 0, 0.0});
            else
                pasos.push_back({CONSTANTE, 0, std::stod(pieza)});
            const Operacion op = pasos.back().op;
            altura += op == VARIABLE || op == CONSTANTE ? 1 : op == DECAE ? 0 : -1;
            if (altura < 1) throw std::runtime_error("árbol mal escrito");
        }
        if (pasos.size() > MAX_PASOS || altura != 1) throw std::runtime_error("árbol vacío, mal escrito o muy grande");
    }

    bool usa(int terminal) const {
        return std::any_of(pasos.begin(), pasos.end(),
                           [&](const Paso& x) { return x.op == VARIABLE && x.indice == terminal; });
    }

    double operator()(const double* terminal) const {
        double pila[MAX_PASOS];
        int p = 0;
        for (const Paso& x : pasos) {
            if (x.op == CONSTANTE) pila[p++] = x.valor;
            else if (x.op == VARIABLE) pila[p++] = terminal[x.indice];
            else if (x.op == DECAE) pila[p - 1] = std::exp(-std::clamp(pila[p - 1], -50.0, 50.0));
            else {
                const double b = pila[--p];
                double& a = pila[p - 1];
                switch (x.op) {
                    case SUMA: a += b; break;
                    case RESTA: a -= b; break;
                    case POR: a *= b; break;
                    case ENTRE: a = std::fabs(b) > 1e-9 ? a / b : 1.0; break;
                    case MINIMO: a = b < a ? b : a; break;
                    default: a = b > a ? b : a; break;
                }
            }
        }
        return std::isnan(pila[0]) ? 0.0 : pila[0];
    }

private:
    static constexpr std::size_t MAX_PASOS = 512;
    enum Operacion { CONSTANTE, VARIABLE, SUMA, RESTA, POR, ENTRE, MINIMO, MAXIMO, DECAE };
    struct Paso { Operacion op; int indice; double valor; };
    std::vector<Paso> pasos;
};

// ---------------------------------------------------------------------------
// Regla de aceptación: temperatura(datos de la corrida)
// ---------------------------------------------------------------------------
// Lo que puede ver un árbol:
// - avance: de 0 (inicio) a 1 (fin de la corrida);
// - aceptados: fracción reciente de cambios aceptados;
// - sin_mejorar: parte de la corrida que ha pasado desde el último mejor calendario;
// - lejos_del_mejor: cuánto cuesta de más el calendario actual que el mejor;
// - exito_*: fracción reciente de aceptados de cada movimiento.
const std::vector<std::string> TERMINALES_REGLA = {"avance", "aceptados", "sin_mejorar", "lejos_del_mejor",
                                                   "exito_kempe", "exito_turnos", "exito_sede", "exito_equipos"};

class Regla {
public:
    explicit Regla(const std::string& texto) {
        std::istringstream s(texto);
        std::string tipo;
        s >> tipo;
        if (tipo == "geometrica") {
            s >> t0 >> t1;
            log_razon = std::log(t1 / t0);
        } else if (tipo == "fija") {
            s >> t0;
        } else if (tipo == "arbol") {
            programa = Programa(s, TERMINALES_REGLA);
            es_arbol = true;
        }
        if (!es_arbol && (!s || (tipo != "geometrica" && tipo != "fija")))
            throw std::runtime_error("regla desconocida: " + texto);
    }

    // Los datos van en el orden de ``TERMINALES_REGLA``. El primero es el avance.
    double operator()(const double* datos) const {
        if (!es_arbol) return log_razon == 0 ? t0 : t0 * std::exp(log_razon * datos[0]);
        return programa(datos);
    }

private:
    bool es_arbol = false;
    double t0 = 0, t1 = 0, log_razon = 0;
    Programa programa;
};

// ---------------------------------------------------------------------------
// Búsqueda
// ---------------------------------------------------------------------------
enum Tipo { KEMPE, TURNOS, SEDE, EQUIPOS, NUM_TIPOS };
constexpr const char* NOMBRES[NUM_TIPOS] = {"kempe", "turnos", "sede", "equipos"};

// Qué movimiento se propone en cada paso: un reparto fijo o, si hay nodos, la
// prioridad que calcula el programa de cada uno.
struct Eleccion {
    std::array<double, NUM_TIPOS> reparto{};
    std::vector<Programa> nodos;
};
// Terminales de cada nodo:
// - avance: de 0 (inicio) a 1 (fin de la corrida);
// - exito: fracción reciente de aceptados de ese movimiento;
// - separacion: turnos entre los dos que cambian, entre T (0 si cambia uno);
// - lejos: distancia entre los lugares que se intercambian, entre la distancia
//   media del torneo. Kempe: las sedes del equipo en los dos turnos. Turnos: el
//   promedio de todos los equipos. Sede y equipos: las casas de los dos equipos;
// - series: series del calendario que cambian.
enum Terminal { AVANCE, EXITO, SEPARACION, LEJOS, SERIES, NUM_TERMINALES };  // el orden de ``ver``
const std::vector<std::string> TERMINALES_NODO = {"avance", "exito", "separacion", "lejos", "series"};

struct Conteo { long long propuestos = 0, evaluados = 0, aceptados = 0, mejoras = 0; };

struct Resultado {
    Calendario mejor;
    int reglas = 0;
    double distancia = 0;
    std::array<Conteo, NUM_TIPOS> conteo;
    std::array<double, PUNTOS_CURVA> curva;  // mejor costo al 5 %, 10 %, ... 100 % de los pasos
};

class Recocido {
public:
    Recocido(const Torneo& torneo, std::uint64_t semilla, double castigo)
        : g(torneo), azar(semilla), castigo(castigo), cal(torneo.inicio) {
        jugables = ((Bits{1} << g.T) - 1) << 1;
        double suma = 0;
        for (int i = 0; i < g.n; i++)
            for (int j = 0; j < g.n; j++) suma += g.distancia[i][j];
        distancia_media = suma / (g.n * (g.n - 1));
        for (int e = 0; e < g.n; e++) anotar(e, jugables);
    }

    Resultado correr(long long pasos, const Eleccion& eleccion, const Regla& regla) {
        Resultado r;
        std::array<double, NUM_TIPOS> exito;
        exito.fill(0.5);
        for (std::size_t k = 0; k < eleccion.nodos.size(); k++) usa_lejos[k] = eleccion.nodos[k].usa(LEJOS);
        double actual = costo_total(), mejor = actual, aceptados = 0.5;
        r.mejor = cal;
        long long siguiente_punto = 0, ultima_mejora = 0;
        int puntos = 0;
        for (long long paso = 0; paso < pasos; paso++) {
            while (paso == siguiente_punto && puntos < PUNTOS_CURVA) {
                if (puntos > 0) r.curva[puntos - 1] = mejor;  // el costo inicial no se guarda
                siguiente_punto = pasos * ++puntos / PUNTOS_CURVA;
            }
            const double avance = static_cast<double>(paso) / static_cast<double>(pasos);
            const double datos[] = {avance, aceptados, static_cast<double>(paso - ultima_mejora) / static_cast<double>(pasos),
                                    std::max(0.0, actual - mejor), exito[KEMPE], exito[TURNOS], exito[SEDE], exito[EQUIPOS]};
            const double temperatura = regla(datos);
            Tipo tipo;
            if (eleccion.nodos.empty()) {
                tipo = elegir_tipo(eleccion.reparto);
                r.conteo[tipo].propuestos++;
                if (!sortear(tipo) || !completar(tipo)) continue;
            } else {
                if (!elegir_con_nodos(eleccion.nodos, avance, exito, tipo)) continue;
                r.conteo[tipo].propuestos++;
            }
            preparar(tipo);
            r.conteo[tipo].evaluados++;
            const double d = tipo == KEMPE || tipo == TURNOS ? diferencia_entre_turnos() : diferencia_al_aplicar(tipo);
            const bool acepta = d <= 0 || (temperatura > 0 && azar.uniforme() < std::exp(-d / temperatura));
            aceptados = 0.99 * aceptados + 0.01 * acepta;
            exito[tipo] = 0.99 * exito[tipo] + 0.01 * acepta;
            if (cada > 0 && paso % cada == 0) anotar_cambio(tipo, ver(tipo, avance, exito[tipo], true), d, acepta);
            if (!acepta) continue;
            aplicar(tipo);
            r.conteo[tipo].aceptados++;
            for (int q = 0; q < cuantos; q++) anotar(equipos[q], cambia[q]);
            actual += d;
            if (actual < mejor - 1e-6) {
                r.conteo[tipo].mejoras++;
                mejor = actual;
                ultima_mejora = paso;
                r.mejor = cal;
            }
        }
        cal = r.mejor;
        r.curva[PUNTOS_CURVA - 1] = costo_total();
        medir(r.distancia, r.reglas);
        return r;
    }

    void tomar_muestra(const std::string& ruta, long long uno_de_cada) {
        muestra.open(ruta);
        if (!muestra) throw std::runtime_error("no se pudo escribir " + ruta);
        cada = uno_de_cada;
        muestra << "tipo";
        for (const auto& t : TERMINALES_NODO) muestra << ',' << t;
        muestra << ",diferencia,aceptado,vacio\n";
    }

private:
    const Torneo& g;
    Azar azar;
    std::ofstream muestra;
    long long cada = 0;
    double castigo;
    Calendario cal;
    Bits jugables;  // turnos 1 a T
    double distancia_media;
    std::array<bool, NUM_TIPOS> usa_lejos{};

    // Datos que se actualizan solo al aceptar un cambio.
    Bits en_turnos[MAX_EQUIPOS][2 * MAX_EQUIPOS] = {};  // turnos de cada equipo por rival y casa (``clave``)
    int exceso[MAX_EQUIPOS] = {};                       // reglas rotas por rachas de cada equipo

    // Movimiento propuesto: qué equipos cambian y en qué turnos.
    int cuantos = 0, equipos[MAX_EQUIPOS];
    Bits cambia[MAX_EQUIPOS];
    int a = 0, b = 0;  // dos turnos, o los dos equipos que se intercambian
    Bits turnos = 0;   // turnos del intercambio de equipos

    // Reglas rotas por rachas: una por cada serie que pasa del máximo seguido.
    int exceso_seguidas(Bits casa) const {
        Bits en_casa = casa & jugables, fuera = ~casa & jugables;
        for (int k = 0; k < g.max_seguidas; k++) {
            en_casa &= en_casa >> 1;
            fuera &= fuera >> 1;
        }
        return std::popcount(en_casa) + std::popcount(fuera);
    }

    // Viaje y reglas rotas de un equipo en los tramos que tocan esos turnos.
    void medir_equipo(int e, Bits cuales, double& km, int& reglas) const {
        for (Bits q = cuales | cuales << 1; q; q &= q - 1) {
            const int t = std::countr_zero(q);
            km += g.distancia[cal.sede[e][t - 1]][cal.sede[e][t]];
            reglas += cal.rival[e][t] == cal.rival[e][t - 1];
        }
        reglas += exceso_seguidas(cal.casa[e]);
    }

    double costo_local() const {
        double km = 0;
        int reglas = 0;
        for (int q = 0; q < cuantos; q++) medir_equipo(equipos[q], cambia[q], km, reglas);
        return km + castigo * reglas;
    }

    // Cuánto sube el costo. El calendario queda como estaba: cada movimiento se
    // deshace al repetirlo.
    double diferencia_al_aplicar(Tipo tipo) {
        const double antes = costo_local();
        aplicar(tipo);
        const double despues = costo_local();
        aplicar(tipo);
        return despues - antes;
    }

    // Lo mismo para Kempe y turnos, sin tocar el calendario: intercambiar los
    // turnos a y b equivale a leerlos al revés.
    double diferencia_entre_turnos() const {
        const auto leer = [&](int t) { return t == a ? b : t == b ? a : t; };
        struct Tramo { int de, a, nuevo_de, nuevo_a; };
        Tramo tramos[4];
        int n = 0;
        const Bits dos = Bits{1} << a | Bits{1} << b;
        for (Bits q = dos | dos << 1; q; q &= q - 1) {
            const int t = std::countr_zero(q);
            tramos[n++] = {t - 1, t, leer(t - 1), leer(t)};
        }
        double km = 0, km_nuevos = 0;
        int reglas = 0, reglas_nuevas = 0;
        for (int q = 0; q < cuantos; q++) {
            const int e = equipos[q];
            const std::uint8_t *sede = cal.sede[e], *rival = cal.rival[e];
            for (int i = 0; i < n; i++) {
                const Tramo& x = tramos[i];
                km += g.distancia[sede[x.de]][sede[x.a]];
                km_nuevos += g.distancia[sede[x.nuevo_de]][sede[x.nuevo_a]];
                reglas += rival[x.de] == rival[x.a];
                reglas_nuevas += rival[x.nuevo_de] == rival[x.nuevo_a];
            }
            reglas += exceso[e];
            const Bits cruza = (cal.casa[e] >> a ^ cal.casa[e] >> b) & 1;
            reglas_nuevas += cruza ? exceso_seguidas(cal.casa[e] ^ dos) : exceso[e];
        }
        return km_nuevos + castigo * reglas_nuevas - (km + castigo * reglas);
    }

    void medir(double& km, int& reglas) const {
        km = 0;
        reglas = 0;
        for (int e = 0; e < g.n; e++) medir_equipo(e, jugables, km, reglas);
    }

    double costo_total() const {
        double km;
        int reglas;
        medir(km, reglas);
        return km + castigo * reglas;
    }

    Tipo elegir_tipo(const std::array<double, NUM_TIPOS>& prob) {
        double r = azar.uniforme();
        for (int k = 0; k < NUM_TIPOS - 1; k++) {
            if (r < prob[k]) return static_cast<Tipo>(k);
            r -= prob[k];
        }
        return EQUIPOS;
    }

    // Un movimiento se hace en tres pasos: sortear los equipos y los turnos,
    // buscar qué otros equipos cambian (``completar``) y anotar los cambios en
    // ``equipos`` y ``cambia`` (``preparar``).
    //   Kempe:   equipo e, turnos a y b        Turnos:  turnos a y b
    //   Sede:    equipo e, turnos a y b        Equipos: equipos a y b, turno t
    struct Opcion {
        int a = 0, b = 0, e = 0, t = 0;
        int series = 0;                    // series que cambian
        std::uint8_t cadena[MAX_EQUIPOS];  // Kempe: los equipos que cambian
        Bits turnos = 0;                   // equipos: los turnos que cambian
    };
    std::array<Opcion, NUM_TIPOS> opcion;

    bool sortear(Tipo tipo) {
        Opcion& o = opcion[tipo];
        if (tipo == SEDE) {
            o.e = azar.entero(g.n);
            o.a = 1 + azar.entero(g.T);
            o.b = turno_en_la_otra_sede(o.e, o.a);
            return o.b != 0;
        }
        if (tipo == EQUIPOS) {
            o.a = azar.entero(g.n);
            o.b = azar.entero(g.n);
            o.t = 1 + azar.entero(g.T);
            return o.a != o.b && cal.rival[o.a][o.t] != o.b;
        }
        o.a = 1 + azar.entero(g.T);
        o.b = 1 + azar.entero(g.T);
        if (o.a == o.b) return false;
        if (tipo == KEMPE) o.e = azar.entero(g.n);
        return true;
    }

    bool completar(Tipo tipo) {
        Opcion& o = opcion[tipo];
        o.series = tipo == SEDE ? 2 : g.n;
        if (tipo == KEMPE) {  // el ciclo de los turnos a y b que pasa por el equipo e
            o.series = 0;
            int e = o.e, t = o.a;
            do {
                o.cadena[o.series++] = static_cast<std::uint8_t>(e);
                e = cal.rival[e][t];
                t = t == o.a ? o.b : o.a;
            } while (e != o.e || t != o.a);
        }
        return tipo != EQUIPOS || completar_equipos(o);
    }

    void preparar(Tipo tipo) {
        const Opcion& o = opcion[tipo];
        cuantos = 0;
        a = o.a;
        b = o.b;
        const Bits dos = Bits{1} << a | Bits{1} << b;
        if (tipo == SEDE) {  // dos series de la misma pareja, una en cada casa, cambian de sede
            turnos = dos;
            agregar(o.e, dos);
            agregar(cal.rival[o.e][a], dos);
        } else if (tipo == TURNOS) {
            for (int e = 0; e < g.n; e++) agregar(e, dos);
        } else if (tipo == KEMPE) {
            for (int q = 0; q < o.series; q++) agregar(o.cadena[q], dos);
        } else {
            turnos = o.turnos;
            Bits toca[MAX_EQUIPOS] = {};
            for (Bits q = turnos; q; q &= q - 1) {
                const int t = std::countr_zero(q);
                toca[cal.rival[a][t]] |= Bits{1} << t;
                toca[cal.rival[b][t]] |= Bits{1} << t;
            }
            toca[a] = toca[b] = turnos;
            for (int e = 0; e < g.n; e++)
                if (toca[e]) agregar(e, toca[e]);
        }
    }

    // Un turno al azar en que la pareja de e en el turno t juega en la otra casa. 0 si no hay.
    int turno_en_la_otra_sede(int e, int t) {
        const Bits opciones = en_turnos[e][clave(e, t) ^ 1];
        return opciones ? elegir_bit(opciones) : 0;
    }

    // Intercambio parcial de equipos (Anagnostopoulos y otros, 2006): igual que
    // CalendarioTurnos.intercambio_equipos.
    bool completar_equipos(Opcion& o) {
        o.turnos = Bits{1} << o.t;
        const int meta = clave(o.a, o.t);
        for (int buscada = clave(o.b, o.t); buscada != meta;) {
            const Bits opciones = en_turnos[o.a][buscada] & ~o.turnos;
            if (!opciones) return false;
            const int t = elegir_bit(opciones);
            o.turnos |= Bits{1} << t;
            buscada = clave(o.b, t);
        }
        o.series = 2 * std::popcount(o.turnos);
        return true;
    }

    // Estructura fija con nodos: sortea una opción de cada movimiento y elige una
    // con una ruleta, según la prioridad que calcula el programa de cada nodo.
    // Si ninguna prioridad es positiva, todas valen igual.
    bool elegir_con_nodos(const std::vector<Programa>& nodos, double avance,
                          const std::array<double, NUM_TIPOS>& exito, Tipo& tipo) {
        std::array<double, NUM_TIPOS> peso{};
        std::array<bool, NUM_TIPOS> vale{};
        double total = 0;
        for (int k = 0; k < NUM_TIPOS; k++) {
            const Tipo este = static_cast<Tipo>(k);
            const Opcion& o = opcion[k];
            vale[k] = sortear(este) && completar(este) && !(k == KEMPE && no_cambia_nada(o));
            if (!vale[k]) continue;
            peso[k] = std::clamp(nodos[k](ver(este, avance, exito[k], usa_lejos[k]).data()), 0.0, 1e12);
            total += peso[k];
        }
        if (total <= 0) {
            for (int k = 0; k < NUM_TIPOS; k++) total += peso[k] = vale[k];
            if (total <= 0) return false;
        }
        double r = azar.uniforme() * total;
        for (int k = 0; k < NUM_TIPOS; k++) {
            if (peso[k] <= 0) continue;
            tipo = static_cast<Tipo>(k);
            if (r < peso[k]) break;
            r -= peso[k];
        }
        return true;
    }

    // Lo que ve un nodo del cambio sorteado, en el orden de ``TERMINALES_NODO``.
    std::array<double, NUM_TERMINALES> ver(Tipo tipo, double avance, double exito, bool con_lejos) const {
        const Opcion& o = opcion[tipo];
        return {avance, exito, tipo == EQUIPOS ? 0.0 : static_cast<double>(std::abs(o.a - o.b)) / g.T,
                con_lejos ? lejos(tipo) / distancia_media : 0.0, static_cast<double>(o.series)};
    }

    void anotar_cambio(Tipo tipo, const std::array<double, NUM_TERMINALES>& visto, double d, bool acepta) {
        muestra << NOMBRES[tipo];
        for (const double x : visto) muestra << ',' << x;
        muestra << ',' << d << ',' << acepta << ',' << (tipo == KEMPE && no_cambia_nada(opcion[tipo])) << '\n';
    }

    // Kempe con una pareja que juega en la misma casa los dos turnos.
    bool no_cambia_nada(const Opcion& o) const {
        return o.series == 2 && (cal.casa[o.e] >> o.a & 1) == (cal.casa[o.e] >> o.b & 1);
    }

    double lejos(Tipo tipo) const {
        const Opcion& o = opcion[tipo];
        if (tipo == EQUIPOS) return g.distancia[o.a][o.b];
        if (tipo == SEDE) return g.distancia[o.e][cal.rival[o.e][o.a]];
        if (tipo == KEMPE) return g.distancia[cal.sede[o.e][o.a]][cal.sede[o.e][o.b]];
        double suma = 0;
        for (int e = 0; e < g.n; e++) suma += g.distancia[cal.sede[e][o.a]][cal.sede[e][o.b]];
        return suma / g.n;
    }

    void agregar(int e, Bits cuales) {
        equipos[cuantos] = e;
        cambia[cuantos++] = cuales;
    }

    void anotar(int e, Bits cuales) {
        exceso[e] = exceso_seguidas(cal.casa[e]);
        for (int k = 0; k < 2 * g.n; k++) en_turnos[e][k] &= ~cuales;
        for (Bits q = cuales; q; q &= q - 1) en_turnos[e][clave(e, std::countr_zero(q))] |= q & -q;
    }

    int clave(int e, int t) const { return 2 * cal.rival[e][t] + static_cast<int>(cal.casa[e] >> t & 1); }

    int elegir_bit(Bits opciones) {
        for (int k = azar.entero(std::popcount(opciones)); k > 0; k--) opciones &= opciones - 1;
        return std::countr_zero(opciones);
    }

    // Aplicar dos veces el mismo movimiento deja el calendario como estaba.
    void aplicar(Tipo tipo) {
        if (tipo == SEDE) {
            for (int q = 0; q < 2; q++) {
                cal.casa[equipos[q]] ^= turnos;
                for (Bits x = turnos; x; x &= x - 1) cal.actualizar_sede(equipos[q], std::countr_zero(x));
            }
        } else if (tipo == EQUIPOS) {
            const Bits distintos = (cal.casa[a] ^ cal.casa[b]) & turnos;
            cal.casa[a] ^= distintos;
            cal.casa[b] ^= distintos;
            for (Bits x = turnos; x; x &= x - 1) {
                const int t = std::countr_zero(x);
                std::swap(cal.rival[a][t], cal.rival[b][t]);
                for (const int e : {a, b}) {
                    const int otro = cal.rival[e][t];
                    cal.rival[otro][t] = static_cast<std::uint8_t>(e);
                    cal.actualizar_sede(e, t);
                    cal.actualizar_sede(otro, t);
                }
            }
        } else {
            for (int q = 0; q < cuantos; q++) {
                const int e = equipos[q];
                std::swap(cal.rival[e][a], cal.rival[e][b]);
                std::swap(cal.sede[e][a], cal.sede[e][b]);
                const Bits x = (cal.casa[e] >> a ^ cal.casa[e] >> b) & 1;
                cal.casa[e] ^= x << a | x << b;
            }
        }
    }
};

// ---------------------------------------------------------------------------
// Entrada y salida
// ---------------------------------------------------------------------------
double segundos_del_hilo() {
#if defined(CLOCK_THREAD_CPUTIME_ID)
    timespec t;
    clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t);
    return static_cast<double>(t.tv_sec) + 1e-9 * static_cast<double>(t.tv_nsec);
#else
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
#endif
}

std::map<std::string, std::string> leer_pares(const std::string& renglon) {
    std::map<std::string, std::string> pares;
    std::istringstream s(renglon);
    std::string pieza;
    while (s >> pieza) {
        const auto igual = pieza.find('=');
        if (igual == std::string::npos) throw std::runtime_error("falta '=' en " + pieza);
        const std::string clave = pieza.substr(0, igual);
        std::string valor = pieza.substr(igual + 1);
        if (clave == "regla") {  // la regla lleva espacios: ocupa el resto del renglón
            std::string resto;
            std::getline(s, resto);
            valor += resto;
        }
        pares[clave] = valor;
    }
    return pares;
}

// Un renglón por equipo y una columna por turno. Positivo: viaja a la casa del
// rival. Negativo: juega en casa. Es el formato de los archivos de Moody.
void guardar(const std::string& ruta, const Torneo& g, const Calendario& c) {
    std::ofstream f(ruta);
    for (int e = 0; e < g.n; e++)
        for (int t = 1; t <= g.T; t++)
            f << (c.casa[e] >> t & 1 ? -1 : 1) * (c.rival[e][t] + 1) << (t < g.T ? "," : "\n");
    if (!f) throw std::runtime_error("no se pudo escribir " + ruta);
}

std::string una_corrida(const std::string& renglon) {
    auto p = leer_pares(renglon);
    const Torneo torneo = leer_torneo(p.at("torneo"));
    const Regla regla(p.at("regla"));
    Eleccion eleccion;
    std::string x;
    if (p.count("nodos")) {
        std::istringstream m(p["nodos"]);
        while (std::getline(m, x, ';')) {
            std::replace(x.begin(), x.end(), ',', ' ');
            std::istringstream piezas(x);
            eleccion.nodos.emplace_back(piezas, TERMINALES_NODO);
        }
        if (eleccion.nodos.size() != NUM_TIPOS) throw std::runtime_error("se necesita un nodo por movimiento");
    } else {
        std::istringstream m(p.at("movimientos"));
        auto& prob = eleccion.reparto;
        for (int k = 0; std::getline(m, x, ',') && k < NUM_TIPOS; k++) prob[k] = std::stod(x);
        if (std::fabs(prob[0] + prob[1] + prob[2] + prob[3] - 1) > 1e-6)
            throw std::runtime_error("los movimientos no suman 1");
    }
    const double inicio = segundos_del_hilo();
    Recocido busqueda(torneo, std::stoull(p.at("semilla")), std::stod(p.at("castigo")));
    if (p.count("muestra")) busqueda.tomar_muestra(p["muestra"], std::stoll(p.at("cada")));
    const Resultado r = busqueda.correr(std::stoll(p.at("pasos")), eleccion, regla);
    const double segundos = segundos_del_hilo() - inicio;
    if (p.count("salida")) guardar(p["salida"], torneo, r.mejor);
    std::ostringstream s;
    s.precision(3);
    s << std::fixed << "reglas=" << r.reglas << " distancia=" << r.distancia << " segundos=" << segundos;
    const std::array<std::pair<const char*, long long Conteo::*>, 4> columnas = {{
        {"propuestos", &Conteo::propuestos}, {"evaluados", &Conteo::evaluados},
        {"aceptados", &Conteo::aceptados}, {"mejoras", &Conteo::mejoras}}};
    for (const auto& [nombre, campo] : columnas) {
        s << ' ' << nombre << '=';
        for (int k = 0; k < NUM_TIPOS; k++) s << (k ? "," : "") << r.conteo[k].*campo;
    }
    s.precision(0);
    s << " curva=";
    for (int k = 0; k < PUNTOS_CURVA; k++) s << (k ? "," : "") << r.curva[k];
    return s.str();
}

int main(int argc, char** argv) {
    const int hilos = argc > 1 ? std::max(1, std::atoi(argv[1])) : 1;
    std::vector<std::string> corridas;
    for (std::string renglon; std::getline(std::cin, renglon);)
        if (!renglon.empty()) corridas.push_back(renglon);
    std::atomic<std::size_t> pendiente{0};
    std::mutex candado;
    auto trabajar = [&] {
        for (std::size_t k; (k = pendiente++) < corridas.size();) {
            std::string salida;
            try {
                salida = una_corrida(corridas[k]);
            } catch (const std::exception& e) {
                salida = std::string("error=") + e.what();
            }
            const std::lock_guard<std::mutex> turno(candado);
            std::cout << "corrida=" << k << ' ' << salida << std::endl;
        }
    };
    std::vector<std::thread> equipo;
    for (int h = 0; h < hilos; h++) equipo.emplace_back(trabajar);
    for (auto& h : equipo) h.join();
}
