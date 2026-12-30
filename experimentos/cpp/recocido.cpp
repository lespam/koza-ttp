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
//   salida=ARCHIVO                     (opcional: guarda la solución)
//   regla=geometrica 1500 200          (siempre al final del renglón)
// Reglas de aceptación:
//   geometrica T0 T1     la temperatura baja de T0 a T1
//   fija T               temperatura constante; con T = 0 solo acepta si no empeora
//   arbol EXPRESIÓN      regla de PG en notación postfija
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
// Regla de aceptación: temperatura(avance, aceptados)
// ---------------------------------------------------------------------------
class Regla {
public:
    explicit Regla(const std::string& texto) {
        std::istringstream s(texto);
        std::string tipo, pieza;
        s >> tipo;
        if (tipo == "geometrica") {
            s >> t0 >> t1;
            log_razon = std::log(t1 / t0);
        } else if (tipo == "fija") {
            s >> t0;
        } else if (tipo == "arbol") {
            static const std::map<std::string, Operacion> nombres = {
                {"avance", AVANCE}, {"aceptados", ACEPTADOS}, {"suma", SUMA}, {"resta", RESTA}, {"por", POR},
                {"entre", ENTRE}, {"minimo", MINIMO}, {"maximo", MAXIMO}, {"decae", DECAE}};
            while (s >> pieza) {
                const auto it = nombres.find(pieza);
                programa.push_back(it != nombres.end() ? Paso{it->second, 0.0} : Paso{CONSTANTE, std::stod(pieza)});
            }
            if (programa.empty() || programa.size() > 512) throw std::runtime_error("árbol vacío o muy grande");
        }
        if (tipo != "arbol" && (!s || (tipo != "geometrica" && tipo != "fija")))
            throw std::runtime_error("regla desconocida: " + texto);
    }

    double operator()(double avance, double aceptados) const {
        if (programa.empty()) return log_razon == 0 ? t0 : t0 * std::exp(log_razon * avance);
        double pila[512];
        int p = 0;
        for (const Paso& x : programa) {
            if (x.op == CONSTANTE) pila[p++] = x.valor;
            else if (x.op == AVANCE) pila[p++] = avance;
            else if (x.op == ACEPTADOS) pila[p++] = aceptados;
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
    enum Operacion { CONSTANTE, AVANCE, ACEPTADOS, SUMA, RESTA, POR, ENTRE, MINIMO, MAXIMO, DECAE };
    struct Paso { Operacion op; double valor; };
    double t0 = 0, t1 = 0, log_razon = 0;
    std::vector<Paso> programa;
};

// ---------------------------------------------------------------------------
// Búsqueda
// ---------------------------------------------------------------------------
enum Tipo { KEMPE, TURNOS, SEDE, EQUIPOS, NUM_TIPOS };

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
    }

    Resultado correr(long long pasos, const std::array<double, NUM_TIPOS>& prob, const Regla& regla) {
        Resultado r;
        double actual = costo_total(), mejor = actual, aceptados = 0.5;
        r.mejor = cal;
        long long siguiente_punto = 0;
        int puntos = 0;
        for (long long paso = 0; paso < pasos; paso++) {
            while (paso == siguiente_punto && puntos < PUNTOS_CURVA) {
                if (puntos > 0) r.curva[puntos - 1] = mejor;  // el costo inicial no se guarda
                siguiente_punto = pasos * ++puntos / PUNTOS_CURVA;
            }
            const double temperatura = regla(static_cast<double>(paso) / static_cast<double>(pasos), aceptados);
            const Tipo tipo = elegir_tipo(prob);
            r.conteo[tipo].propuestos++;
            if (!proponer(tipo)) continue;
            r.conteo[tipo].evaluados++;
            const double antes = costo_local();
            aplicar(tipo);
            const double d = costo_local() - antes;
            const bool acepta = d <= 0 || (temperatura > 0 && azar.uniforme() < std::exp(-d / temperatura));
            aceptados = 0.99 * aceptados + 0.01 * acepta;
            if (!acepta) {
                aplicar(tipo);  // cada movimiento se deshace al repetirlo
                continue;
            }
            r.conteo[tipo].aceptados++;
            actual += d;
            if (actual < mejor - 1e-6) {
                r.conteo[tipo].mejoras++;
                mejor = actual;
                r.mejor = cal;
            }
        }
        cal = r.mejor;
        r.curva[PUNTOS_CURVA - 1] = costo_total();
        medir(r.distancia, r.reglas);
        return r;
    }

private:
    const Torneo& g;
    Azar azar;
    double castigo;
    Calendario cal;
    Bits jugables;  // turnos 1 a T

    // Movimiento propuesto: qué equipos cambian y en qué turnos.
    int cuantos = 0, equipos[MAX_EQUIPOS];
    Bits cambia[MAX_EQUIPOS];
    int a = 0, b = 0;  // dos turnos, o los dos equipos que se intercambian
    Bits turnos = 0;   // turnos del intercambio de equipos

    // Reglas rotas por rachas: una por cada serie que pasa del máximo seguido.
    int exceso_seguidas(int e) const {
        Bits en_casa = cal.casa[e] & jugables, fuera = ~cal.casa[e] & jugables;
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
        reglas += exceso_seguidas(e);
    }

    double costo_local() const {
        double km = 0;
        int reglas = 0;
        for (int q = 0; q < cuantos; q++) medir_equipo(equipos[q], cambia[q], km, reglas);
        return km + castigo * reglas;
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

    bool proponer(Tipo tipo) {
        cuantos = 0;
        if (tipo == SEDE) return proponer_sede();
        if (tipo == EQUIPOS) return proponer_equipos();
        a = 1 + azar.entero(g.T);
        b = 1 + azar.entero(g.T);
        if (a == b) return false;
        const Bits dos = Bits{1} << a | Bits{1} << b;
        if (tipo == TURNOS) {
            for (int e = 0; e < g.n; e++) agregar(e, dos);
        } else {  // cadena de Kempe: el ciclo de los turnos a y b que pasa por un equipo
            const int inicio = azar.entero(g.n);
            int e = inicio, t = a;
            do {
                agregar(e, dos);
                e = cal.rival[e][t];
                t = t == a ? b : a;
            } while (e != inicio || t != a);
        }
        return true;
    }

    // Dos series de la misma pareja, una en cada casa, cambian de sede.
    bool proponer_sede() {
        const int e = azar.entero(g.n), t1 = 1 + azar.entero(g.T), otro = cal.rival[e][t1];
        const Bits lado = cal.casa[e] >> t1 & 1 ? ~cal.casa[e] : cal.casa[e];
        Bits opciones = 0;
        for (int t = 1; t <= g.T; t++) opciones |= static_cast<Bits>(cal.rival[e][t] == otro) << t;
        opciones &= lado;
        if (!opciones) return false;
        turnos = Bits{1} << t1 | Bits{1} << elegir_bit(opciones);
        agregar(e, turnos);
        agregar(otro, turnos);
        return true;
    }

    // Intercambio parcial de equipos (Anagnostopoulos y otros, 2006): igual que
    // CalendarioTurnos.intercambio_equipos.
    bool proponer_equipos() {
        a = azar.entero(g.n);
        b = azar.entero(g.n);
        const int inicio = 1 + azar.entero(g.T);
        if (a == b || cal.rival[a][inicio] == b) return false;
        Bits por_clave[2 * MAX_EQUIPOS] = {};
        for (int t = 1; t <= g.T; t++) por_clave[clave(a, t)] |= Bits{1} << t;
        turnos = Bits{1} << inicio;
        const int meta = clave(a, inicio);
        for (int buscada = clave(b, inicio); buscada != meta;) {
            const Bits opciones = por_clave[buscada] & ~turnos;
            if (!opciones) return false;
            const int t = elegir_bit(opciones);
            turnos |= Bits{1} << t;
            buscada = clave(b, t);
        }
        Bits toca[MAX_EQUIPOS] = {};
        for (Bits q = turnos; q; q &= q - 1) {
            const int t = std::countr_zero(q);
            toca[cal.rival[a][t]] |= Bits{1} << t;
            toca[cal.rival[b][t]] |= Bits{1} << t;
        }
        toca[a] = toca[b] = turnos;
        for (int e = 0; e < g.n; e++)
            if (toca[e]) agregar(e, toca[e]);
        return true;
    }

    void agregar(int e, Bits cuales) {
        equipos[cuantos] = e;
        cambia[cuantos++] = cuales;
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
    std::array<double, NUM_TIPOS> prob{};
    std::istringstream m(p.at("movimientos"));
    std::string x;
    for (int k = 0; std::getline(m, x, ',') && k < NUM_TIPOS; k++) prob[k] = std::stod(x);
    if (std::fabs(prob[0] + prob[1] + prob[2] + prob[3] - 1) > 1e-6)
        throw std::runtime_error("los movimientos no suman 1");
    const double inicio = segundos_del_hilo();
    Recocido busqueda(torneo, std::stoull(p.at("semilla")), std::stod(p.at("castigo")));
    const Resultado r = busqueda.correr(std::stoll(p.at("pasos")), prob, regla);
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
