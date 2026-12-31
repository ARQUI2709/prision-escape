"""Un jugador automático que solo usa la API pública: joystick, acciones y paneles.

Cada plan es un generador que entrega el joystick (mx, my) de cada cuadro. Si lo persiguen o lo
atrapan, el plan se abandona y vuelve a empezar desde la situación en que haya quedado.

Un Grupo son varios bots en la misma partida. Se ayudan como lo haría un grupo que conversa: cuentan entre todos lo que
ya tienen, dejan todo en el escondite y de noche unos abren el camino y los demás salen cuando está listo.
"""
from math import cos, sin, sqrt

from juego.datos.mapa_patio4 import (
    ALTO, ANCHO, CHAZA, ESCONDITE, FILAS, HUECO, LITERAS, PUERTA_CELDA, ROCAS, SOLIDOS,
)
from juego.datos.objetos import OBJETOS, RECETAS
from juego.nucleo.presos import hay_tendero
from juego.nucleo.reflectores import posiciones
from juego.nucleo.reglas import ACTIVIDADES_TIENDA

DT = 1 / 30
QUIETO = (0, 0)
VECINAS = ((0, 1), (-1, 0), (1, 0), (0, -1))
SALTOS = (ANCHO, -1, 1, -ANCHO)
PISO = bytearray([0 if dibujo in SOLIDOS else 1 for fila in FILAS for dibujo in fila])
MURO = bytearray([1 if dibujo in '#M' else 0 for fila in FILAS for dibujo in fila])
METAS = {
    'tunel': {'pala': 2, 'tapete': 1, 'muneco': 1},
    'malla': {'ganzua': 1, 'cortafrio': 1, 'muneco': 1},
}
LLEVAR = {
    'tunel': ('pala', 'tapete', 'muneco', 'arepa', 'tinto'),
    'malla': ('ganzua', 'cortafrio', 'muneco'),
}
# En grupo, lo que lleva de noche cada uno según su turno; los demás solo llevan su muñeco
LLEVAR_EN_GRUPO = {
    'tunel': (('muneco', 'pala', 'tapete', 'arepa', 'tinto'), ('muneco', 'pala', 'arepa', 'tinto')),
    'malla': (('muneco', 'ganzua', 'cortafrio'),),
}
PUERTA_PATIO = (26, 28)
CORTE_PATIO = (15, 37)       # aquí no llega la luz de los reflectores
CORTE_AFUERA = (15, 41)
MARGEN_VISTA = 1.2          # se cuida un poco más allá de lo que alcanza a ver un guardia
PRUDENTE2 = 3.5 ** 2          # más cerca que esto, ni por la espalda: se puede dar vuelta
COSENO_CUIDADO = 0.35
HORA_LIMITE_NOCHE = 1640    # más tarde ya no arranca una fuga


def letra(x, y):
    return FILAS[y][x] if 0 <= x < ANCHO and 0 <= y < ALTO else '~'


CAJONES = [(x, y) for y in range(ALTO) for x in range(ANCHO) if letra(x, y) == 'k' and (x, y) != ESCONDITE]


class Bot:
    def __init__(self, partida, ruta, saquea_celdas=True, grupo=None):
        self.p = partida
        self.ruta = ruta
        self.grupo = grupo
        self.saquea_celdas = saquea_celdas
        self.rocas = []             # solo las que ya vio
        self.plan = self.vivir()
        self.huyendo = False
        self.cuadros = 0
        self.persecuciones = 0
        self.evadidas = 0
        self.ojos = []
        self.tapa = MURO

    # --- motor ---
    def jugar(self, dias):
        """Juega hasta ganar o hasta que pasen `dias`. Devuelve True si escapó."""
        while self.p.estado != 'libre' and self.p.dia <= dias:
            self.cuadro()
        return self.p.estado == 'libre'

    def cuadro(self):
        mx, my = self.decidir()
        self.p.actualizar(DT, mx, my)
        self.p.tomar_eventos()

    def decidir(self):
        """Hace lo que toque y devuelve el joystick de este cuadro."""
        p = self.p
        self.cuadros += 1
        if p.estado == 'calabozo':
            p.continuar()
            self.plan = self.vivir()
            self.huyendo = False
            if p.estado == 'calabozo':      # los demás siguen: toca esperar
                return QUIETO
        if p.persecucion != self.huyendo:
            self.huyendo = p.persecucion
            if self.huyendo:
                self.persecuciones += 1
                self.plan = self.huir()
            else:
                self.evadidas += 1
                self.plan = self.vivir()
        return next(self.plan)

    # --- moverse ---
    def aqui(self):
        return int(self.p.jugador.x), int(self.p.jugador.y)

    def cuadricula(self):
        """1 en cada casilla que hoy se puede pisar, indexada con y * ANCHO + x."""
        p = self.p
        if p.jugador.capa == 1:
            libre = bytearray(ANCHO * ALTO)
            for x, y in p.tunel.cavadas:
                libre[y * ANCHO + x] = 1
            return libre
        libre = bytearray(PISO)
        for x, y, _ in p.mapa.puertas:
            libre[y * ANCHO + x] = 1 if p.mapa.puerta_abierta(x, y) else 0
        for x, y in p.mapa.cortes:
            libre[y * ANCHO + x] = 1
        if p.mapa.segunda_litera:
            x, y = LITERAS[1]
            libre[y * ANCHO + x] = libre[(y + 1) * ANCHO + x] = 0
        return libre

    def camino(self, meta, evitar=None):
        """Casillas hasta `meta`; si no se puede pisar, hasta la vecina desde donde se alcanza."""
        libre = self.cuadricula()
        x, y = self.aqui()
        inicio = y * ANCHO + x
        final = meta[1] * ANCHO + meta[0]
        metas = (final,) if libre[final] else (final - 1, final + 1, final - ANCHO, final + ANCHO)
        anterior = {inicio: -1}
        cola = [inicio]
        for actual in cola:
            if actual in metas:
                pasos = []
                while actual >= 0:
                    pasos.append((actual % ANCHO, actual // ANCHO))
                    actual = anterior[actual]
                pasos.reverse()
                return pasos
            for salto in SALTOS:
                otra = actual + salto
                if 0 <= otra < len(libre) and libre[otra] and otra not in anterior and not (evitar and evitar(otra)):
                    anterior[otra] = actual
                    cola.append(otra)
        return None

    def hacia(self, casilla):
        """Joystick a fondo hacia el centro de una casilla, sin pasarse."""
        dx = casilla[0] + 0.5 - self.p.jugador.x
        dy = casilla[1] + 0.5 - self.p.jugador.y
        d = sqrt(dx * dx + dy * dy)
        if d < 0.08:
            return QUIETO
        fuerza = min(1.0, max(0.2, d / (5.0 * DT)))
        return dx / d * fuerza, dy / d * fuerza

    def en_centro(self, casilla):
        return self.hacia(casilla) == QUIETO

    def ir(self, meta, seguir=None):
        """Camina hasta la casilla (o al lado, si es un mueble). `seguir()` falso lo interrumpe."""
        pasos = self.camino(meta)
        if pasos is None:
            yield QUIETO
            return False
        for casilla in pasos[1:] or pasos:
            for _ in range(60):
                if seguir and not seguir():
                    return False
                if self.en_centro(casilla):
                    break
                yield self.hacia(casilla)
            else:
                return False        # algo lo frenó: que decida de nuevo
        return True

    def ofrecida(self, id_accion, casilla=None):
        for accion in self.p.acciones():
            if accion['id'] == id_accion and (casilla is None or (accion['x'], accion['y']) == casilla):
                return accion
        return None

    def usar_en(self, casilla, id_accion):
        """Va, mira hacia la casilla y hace la acción. Devuelve True si la completó."""
        if not (yield from self.ir(casilla)):
            return False
        x, y = self.aqui()
        for _ in range(8):
            if self.ofrecida(id_accion, casilla):
                break
            dx, dy = casilla[0] - x, casilla[1] - y
            yield (dx * 0.3, dy * 0.3)
        return (yield from self.hacer(id_accion))

    def hacer(self, id_accion):
        p = self.p
        accion = self.ofrecida(id_accion)
        if not accion or accion['bloqueo'] or not p.iniciar_accion(id_accion):
            yield QUIETO
            return False
        yield QUIETO                # las inmediatas también gastan un cuadro
        while p.accion_en_curso:
            yield QUIETO
        return True

    # --- cosas ---
    def cuenta(self, id_objeto):
        """Cuántos hay a mano: en el escondite y en el bolso propio o de cualquiera del grupo."""
        total = 0
        casillas = list(self.p.escondite.casillas)
        for bot in self.companeros() or [self]:
            casillas += bot.p.bolso.casillas
        for casilla in casillas:
            if casilla[0] == id_objeto:
                total += 1
        return total

    def companeros(self):
        """Los bots del grupo que no se han fugado, por turno y contándose a sí mismo; vacío si juega solo."""
        return [bot for bot in self.grupo.bots if bot.p.estado != 'libre'] if self.grupo else []

    def turno(self):
        """El primero que siga en juego abre el camino."""
        activos = [bot for bot in self.companeros() if bot.p.estado == 'jugando']
        return activos.index(self) if self in activos else 0

    def pendientes(self):
        """{producto: cuántos faltan} de la ruta elegida."""
        p = self.p
        faltan = {}
        for producto, cuantos in METAS[self.ruta].items():
            cuantos -= self.cuenta(producto)
            if producto == 'tapete' and p.tunel.tapado:
                cuantos -= 1
            if producto == 'muneco':        # uno por cama
                bots = self.companeros() or [self]
                cuantos += len(bots) - 1 - len([bot for bot in bots if bot.p.cama_muneco])
            if producto == 'pala' and len(p.tunel.cavadas) > 8:
                cuantos -= 1
            if cuantos > 0:
                faltan[producto] = cuantos
        return faltan

    def faltantes(self):
        """{ingrediente: cuántos faltan por conseguir}."""
        necesita = {}
        faltan = self.pendientes()
        for producto, ingredientes in RECETAS:
            for ingrediente in ingredientes:
                necesita[ingrediente] = necesita.get(ingrediente, 0) + faltan.get(producto, 0)
        return {i: n - self.cuenta(i) for i, n in necesita.items() if n > self.cuenta(i)}

    def sirve(self, id_objeto):
        """¿Vale la pena conservarlo?"""
        if OBJETOS[id_objeto]['energia'] or id_objeto in METAS[self.ruta]:
            return True
        necesita = 0
        faltan = self.pendientes()
        for producto, ingredientes in RECETAS:
            if id_objeto in ingredientes:
                necesita += faltan.get(producto, 0)
        return self.cuenta(id_objeto) <= necesita

    def ordenar_bolso(self):
        """Arma lo que se pueda, se come lo que haga falta y bota lo que no sirve."""
        p = self.p
        pendientes = self.pendientes()
        for receta in p.recetas():
            if receta['posible'] and receta['id'] in pendientes:
                p.fabricar(receta['id'])
        for i in range(len(p.bolso.casillas) - 1, -1, -1):
            id_objeto = p.bolso.casillas[i][0]
            energia = OBJETOS[id_objeto]['energia']
            if energia and (p.energia <= 100 - energia or p.bolso.lleno):
                if not p.usar(i):
                    p.botar(i)
            elif not self.sirve(id_objeto):
                p.botar(i)

    def esculcar(self, casillas, seguir=None):
        for casilla in casillas:
            if seguir and not seguir():
                return
            if self.p.mapa.esculcado(casilla[0], casilla[1]) or self.p.bolso.lleno:
                continue
            yield from self.usar_en(casilla, 'esculcar')
            self.ordenar_bolso()

    def comprar(self):
        p = self.p
        yield from self.ir((CHAZA[0], CHAZA[1] + 1))
        while p.actividad in ACTIVIDADES_TIENDA and not hay_tendero(p.presos):
            yield QUIETO
        for i in range(len(p.tienda())):
            articulo = p.tienda()[i]
            while articulo['alcanza'] and self.faltantes().get(articulo['id'], 0) > 0 and not p.bolso.lleno:
                if not p.comprar(i):
                    break
                self.ordenar_bolso()
                articulo = p.tienda()[i]
        yield QUIETO

    # --- el día ---
    def vivir(self):
        while True:
            actividad = self.p.actividad
            if self.p.jugador.capa == 1 and not self.p.es_noche:
                yield from self.salir_del_hueco()
            self.ordenar_bolso()
            if actividad in ('conteo', 'conteo_noche'):
                yield from self.contarse(actividad)
            elif actividad in ('desayuno', 'almuerzo', 'cena'):
                yield from self.comer()
            elif actividad == 'trabajo':
                yield from self.trabajar()
            elif actividad == 'patio':
                yield from self.patio()
            elif actividad == 'libre':
                yield from self.tiempo_libre()
            else:
                yield from self.noche()
            if self.p.actividad == actividad:
                yield from self.esperar(actividad)

    def esperar(self, actividad):
        while self.p.actividad == actividad:
            yield QUIETO

    def contarse(self, actividad):
        if actividad == 'conteo' and self.p.cama_muneco:
            yield from self.usar_en(self.p.cama, 'quitar_muneco')
        if actividad == 'conteo':
            yield from self.organizar(())
        yield from self.ir((19, 13))
        for _ in range(int(2.5 / DT)):
            yield QUIETO
        yield from self.esculcar([(25, 12), (39, 14)], lambda: self.p.actividad == actividad)

    def organizar(self, llevar):
        """En el escondite: arma lo que se pueda con lo de ambos lados y deja en el bolso solo `llevar`."""
        p = self.p
        yield from self.usar_en(ESCONDITE, 'escondite')
        self.vaciar_bolso(())
        for producto in self.pendientes():
            for resultado, ingredientes in RECETAS:
                if resultado == producto and all([self.cuenta(i) > 0 for i in ingredientes]):
                    for ingrediente in ingredientes:
                        p.sacar(self.en_escondite(ingrediente))
                    p.fabricar(producto)
                    self.vaciar_bolso(())
        for id_objeto in llevar:
            while self.en_escondite(id_objeto) >= 0 and p.sacar(self.en_escondite(id_objeto)):
                pass

    def en_escondite(self, id_objeto):
        for i, casilla in enumerate(self.p.escondite.casillas):
            if casilla[0] == id_objeto:
                return i
        return -1

    def vaciar_bolso(self, salvo):
        p = self.p
        for i in range(len(p.bolso.casillas) - 1, -1, -1):
            if p.bolso.casillas[i][0] not in salvo:
                p.guardar(i)

    def comer(self):
        actividad = self.p.actividad
        yield from self.usar_en((17, 23), 'comer')
        yield from self.esculcar([(6, 23)], lambda: self.p.actividad == actividad)
        yield from self.ir((12, 27))

    def trabajar(self):
        yield from self.ir((33, 24))
        for _ in range(6):
            if self.p.actividad != 'trabajo' or not (yield from self.usar_en((34, 25), 'trabajar')):
                break
        yield from self.esculcar([(30, 23), (39, 23), (39, 27)], lambda: self.p.actividad == 'trabajo')

    def patio(self):
        yield from self.comprar()
        yield from self.esculcar([(23, 29)], lambda: self.p.actividad == 'patio')

    def tiempo_libre(self):
        def queda_tiempo():
            return self.p.actividad == 'libre'
        if not self.faltantes():
            return
        yield from self.esculcar([(30, 18), (35, 16), (36, 16), (39, 20), (6, 20)], queda_tiempo)
        if self.saquea_celdas:
            for casilla in CAJONES:
                self.observar()
                if queda_tiempo() and self.faltantes() and not self.vigilada(casilla[1] * ANCHO + casilla[0]):
                    yield from self.esculcar([casilla], queda_tiempo)

    # --- la noche ---
    def noche(self):
        p = self.p
        if p.zona != 'celda_propia' and p.es_noche and self.ruta == 'malla' and p.bolso.tiene('cortafrio'):
            yield from self.noche_de_malla()
            return
        if self.grupo:
            yield from self.noche_en_grupo()
            return
        yield from self.ir((17, 17))
        yield from self.organizar(LLEVAR[self.ruta])
        while p.actividad == 'celda' and not p.es_noche:
            yield QUIETO
        lista = not self.pendientes() or (self.ruta == 'tunel' and p.tunel.abierto and p.bolso.tiene('pala'))
        if lista and p.minuto < HORA_LIMITE_NOCHE:
            if self.ruta == 'tunel':
                yield from self.noche_de_tunel()
            else:
                yield from self.noche_de_malla()
        yield from self.acostarse()

    def noche_en_grupo(self):
        """Uno o dos abren el camino; los demás esperan en la celda con el muñeco puesto y salen cuando esté abierto."""
        p = self.p
        yield from self.ir((17, 17))
        yield from self.organizar(())       # primero dejan todo, luego cada uno toma lo suyo
        while p.actividad == 'celda' and not p.es_noche:
            yield QUIETO
        self.tomar(self.lo_que_llevo())
        tarde = p.minuto >= HORA_LIMITE_NOCHE and not self.camino_abierto()
        if (self.pendientes() and not self.camino_abierto()) or tarde:
            yield from self.acostarse()
            return
        if not p.cama_muneco:
            yield from self.usar_en(p.cama, 'poner_muneco')
        while p.es_noche and p.zona == 'celda_propia' and not self.camino_abierto():
            if p.bolso.tiene('pala'):
                yield from self.noche_de_tunel()
                break
            if p.bolso.tiene('cortafrio'):
                yield from self.noche_de_malla()
                break
            if not self.alguien_afuera():
                break
            yield QUIETO
        if self.camino_abierto() and p.es_noche:
            if self.ruta == 'tunel':
                yield from self.noche_de_tunel()
            else:
                yield from self.noche_de_malla()
        yield from self.acostarse()

    def lo_que_llevo(self):
        turnos = LLEVAR_EN_GRUPO[self.ruta]
        return turnos[self.turno()] if self.turno() < len(turnos) else ('muneco',)

    def tomar(self, llevar):
        """Uno de cada cosa, junto al escondite."""
        for id_objeto in llevar:
            if self.en_escondite(id_objeto) >= 0 and not self.p.bolso.tiene(id_objeto):
                if id_objeto != 'muneco' or not self.p.cama_muneco:
                    self.p.sacar(self.en_escondite(id_objeto))

    def camino_abierto(self):
        """Ya se puede llegar hasta afuera."""
        if self.ruta == 'tunel':
            return self.fondo() != HUECO
        return self.p.mapa.malla_cortada(CORTE_AFUERA[0], CORTE_AFUERA[1])

    def alguien_afuera(self):
        """Algún compañero sigue abriendo el camino."""
        herramienta = 'pala' if self.ruta == 'tunel' else 'cortafrio'
        for bot in self.companeros():
            if bot is not self and bot.p.estado == 'jugando' and not bot.p.durmiendo and bot.p.bolso.tiene(herramienta):
                return True
        return False

    def acostarse(self):
        p = self.p
        if p.zona != 'celda_propia' or not p.es_noche:
            return
        if p.cama_muneco:
            yield from self.usar_en(self.p.cama, 'quitar_muneco')
        yield from self.organizar(())
        yield from self.usar_en((self.p.cama[0], self.p.cama[1] + 1), 'dormir')

    def salir_del_hueco(self):
        yield from self.ir(HUECO)
        yield from self.hacer('subir')

    def noche_de_tunel(self):
        p = self.p
        if not p.cama_muneco:
            yield from self.usar_en(self.p.cama, 'poner_muneco')
        while not p.tunel.abierto and self.puede('picar'):
            yield from self.usar_en(HUECO, 'picar')
        if not p.tunel.tapado:
            yield from self.usar_en(HUECO, 'tapar')
        if p.tunel.abierto and p.tunel.tapado:
            yield from self.usar_en(HUECO, 'bajar')
            yield from self.cavar_hasta_salir()
            yield from self.salir_del_hueco()

    def puede(self, id_accion):
        return self.p.bolso.tiene('pala') and self.p.energia >= (3 if id_accion == 'picar' else 5)

    def cavar_hasta_salir(self):
        p = self.p
        while p.es_noche:
            self.ordenar_bolso()
            if self.ofrecida('salir'):
                yield from self.hacer('salir')
            siguiente = self.proxima_por_cavar()
            if siguiente is not None and not self.puede('cavar'):
                return
            if siguiente is None:
                yield from self.ir(self.fondo())
                continue
            yield from self.usar_en(siguiente, 'cavar')

    def fondo(self):
        for casilla in self.p.tunel.cavadas:
            if letra(casilla[0], casilla[1]) == '~':
                return casilla
        return HUECO

    def proxima_por_cavar(self):
        """Primera casilla sin cavar del camino que menos falta por cavar, según las rocas que ha visto."""
        self.mirar_rocas()
        anterior = {HUECO: None}
        frente = [HUECO]
        while frente:
            despues = []            # casillas que cuestan una cavada más
            for actual in frente:
                x, y = actual
                if letra(x, y) == '~':
                    return self.primera_sin_cavar(anterior, actual)
                for dx, dy in VECINAS:
                    otra = (x + dx, y + dy)
                    if otra in anterior or otra in self.rocas or not (0 < otra[0] < ANCHO - 1 and 0 < otra[1] < ALTO - 1):
                        continue
                    if self.p.tunel.es_cavada(otra[0], otra[1]):
                        anterior[otra] = actual
                        frente.append(otra)
                    elif otra not in despues:
                        despues.append(otra)
                        anterior[otra] = actual
            frente = despues
        return None

    def primera_sin_cavar(self, anterior, actual):
        sin_cavar = None
        while actual is not None:
            if not self.p.tunel.es_cavada(actual[0], actual[1]):
                sin_cavar = actual
            actual = anterior[actual]
        return sin_cavar

    def mirar_rocas(self):
        """Con la luz del túnel se ven las rocas cercanas."""
        x, y = self.aqui()
        for roca in ROCAS:
            if roca not in self.rocas and abs(roca[0] - x) <= 3 and abs(roca[1] - y) <= 3:
                self.rocas.append(roca)

    def noche_de_malla(self):
        """Sale de la celda, cruza el patio y corta las dos mallas. Se puede retomar a medio camino."""
        p = self.p
        if p.zona == 'celda_propia' and not p.mapa.puerta_abierta(PUERTA_CELDA[0], PUERTA_CELDA[1]):
            if not p.cama_muneco:
                yield from self.usar_en(self.p.cama, 'poner_muneco')
            yield from self.ir((18, 16))
            while not self.despejado((18, 14), 8):
                yield QUIETO
            yield from self.usar_en(PUERTA_CELDA, 'ganzua')
        while p.es_noche:
            if p.mapa.malla_cortada(CORTE_AFUERA[0], CORTE_AFUERA[1]):
                yield from self.escurrirse(self.siguiente_tramo())
            elif p.mapa.malla_cortada(CORTE_PATIO[0], CORTE_PATIO[1]):
                yield from self.escurrirse((CORTE_PATIO[0], CORTE_PATIO[1] - 1))
                yield from self.trabajar_a_escondidas((CORTE_AFUERA[0], CORTE_AFUERA[1] - 1), CORTE_AFUERA, 'cortar', 5)
            elif p.mapa.puerta_abierta(PUERTA_PATIO[0], PUERTA_PATIO[1]):
                yield from self.escurrirse((CORTE_PATIO[0], CORTE_PATIO[1] - 1))
                yield from self.trabajar_a_escondidas(None, CORTE_PATIO, 'cortar', 3.4)
            else:
                yield from self.escurrirse((PUERTA_PATIO[0], PUERTA_PATIO[1] - 1))
                yield from self.trabajar_a_escondidas(None, PUERTA_PATIO, 'ganzua', 2.8)
            yield QUIETO

    def siguiente_tramo(self):
        """Con todo abierto, el bot solo va derecho afuera; quien sale después de otro cruza la prisión por partes."""
        y = self.aqui()[1]
        if self.grupo and y < PUERTA_PATIO[1] - 1:
            return PUERTA_PATIO[0], PUERTA_PATIO[1] - 1
        if self.grupo and y < CORTE_PATIO[1] - 1:
            return CORTE_PATIO[0], CORTE_PATIO[1] - 1
        return CORTE_AFUERA[0], CORTE_AFUERA[1] + 1

    def trabajar_a_escondidas(self, puesto, casilla, id_accion, segundos):
        """Espera un rato sin luces ni guardias cerca, va al `puesto` si hace falta y hace la acción."""
        puesto = puesto or self.aqui()
        while not self.hay_ventana(puesto, segundos):
            if self.me_ven():
                yield from self.apartarse()
                return
            yield QUIETO
        if (yield from self.ir(puesto)):
            yield from self.usar_en(casilla, id_accion)

    def hay_ventana(self, casilla, segundos):
        """Quien ya le contó los pasos a los reflectores sabe cuánto tardan en volver."""
        self.observar()
        if not self.despejado(casilla, 9) or self.vigilada(casilla[1] * ANCHO + casilla[0]):
            return False
        for i in range(int(segundos * 4) + 1):
            for lx, ly, radio in posiciones(self.p.minuto + i):
                if (casilla[0] + 0.5 - lx) ** 2 + (casilla[1] + 0.5 - ly) ** 2 < (radio + 0.6) ** 2:
                    return False
        return True

    # --- sigilo ---
    def despejado(self, casilla, distancia):
        """Ningún guardia está a esa distancia de la casilla."""
        for guardia in self.p.guardias:
            if abs(guardia.x - casilla[0]) + abs(guardia.y - casilla[1]) < distancia:
                return False
        return True

    def observar(self):
        """Lo que se ve en pantalla en este instante: qué tapa la vista, guardias y luces."""
        p = self.p
        self.tapa = bytearray(MURO)
        for x, y, _ in p.mapa.puertas:
            self.tapa[y * ANCHO + x] = 0 if p.mapa.puerta_abierta(x, y) else 1
        self.ojos = []
        for guardia in p.guardias:
            coseno, seno = cos(guardia.angulo), sin(guardia.angulo)
            adelanto = 1.2 if guardia.moviendo else 0
            self.ojos.append((guardia.x, guardia.y, guardia.x + coseno * adelanto, guardia.y + seno * adelanto,
                              coseno, seno, (guardia.rango + MARGEN_VISTA) ** 2))

    def hay_vista(self, x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        pasos = int(max(abs(dx), abs(dy)) * 2) + 1
        salida = int(y0) * ANCHO + int(x0)
        for i in range(1, pasos):
            casilla = int(y0 + dy * i / pasos) * ANCHO + int(x0 + dx * i / pasos)
            if self.tapa[casilla] and casilla != salida:
                return False
        return True

    def vigilada(self, i):
        """¿Un guardia (o un reflector) ve o está por ver la casilla `i`? Usa lo último que observó."""
        x, y = i % ANCHO + 0.5, i // ANCHO + 0.5
        for ox, oy, gx, gy, coseno, seno, alcance2 in self.ojos:
            dx, dy = x - gx, y - gy
            d2 = dx * dx + dy * dy
            if d2 > alcance2:
                continue
            if d2 < PRUDENTE2 or dx * coseno + dy * seno >= sqrt(d2) * COSENO_CUIDADO:
                if self.hay_vista(ox, oy, x, y):
                    return True
        for lx, ly, radio in self.p.reflectores:
            if (x - lx) ** 2 + (y - ly) ** 2 < (radio + 1.6) ** 2:
                return True
        return False

    def me_ven(self):
        x, y = self.aqui()
        self.observar()
        return self.vigilada(y * ANCHO + x)

    def escurrirse(self, meta):
        """Va a `meta` rodeando lo que está vigilado; si no hay por dónde, espera en un sitio seguro."""
        for _ in range(int(90 / DT)):
            self.observar()
            pasos = self.camino(meta, self.vigilada)
            if pasos and len(pasos) == 1:
                return True
            if pasos:
                for _ in range(8):
                    if self.en_centro(pasos[1]):
                        break
                    yield self.hacia(pasos[1])
            elif self.me_ven():
                yield from self.apartarse()
            else:
                for _ in range(6):
                    yield QUIETO
            if not self.p.es_noche:
                break
        return False

    def apartarse(self):
        """Un paso hacia la casilla sin vigilancia más cercana."""
        libre = self.cuadricula()
        x, y = self.aqui()
        inicio = y * ANCHO + x
        anterior = {inicio: -1}
        cola = [inicio]
        for actual in cola:
            if len(cola) > 160:
                break
            if actual != inicio and not self.vigilada(actual):
                while anterior[actual] != inicio:
                    actual = anterior[actual]
                for _ in range(6):
                    yield self.hacia((actual % ANCHO, actual // ANCHO))
                return
            for salto in SALTOS:
                if libre[actual + salto] and actual + salto not in anterior:
                    anterior[actual + salto] = actual
                    cola.append(actual + salto)
        yield QUIETO

    # --- persecución ---
    def huir(self):
        """Corre a la casilla a la que llega antes que todos y que deja más lejos a los guardias."""
        while True:
            pasos = self.mejor_escape()
            for casilla in pasos[1:4] or [self.aqui()]:
                for _ in range(8):
                    if self.en_centro(casilla):
                        break
                    yield self.hacia(casilla)
            if len(pasos) < 2:
                yield QUIETO

    def distancias(self, origenes, maximo):
        """Pasos desde el origen más cercano a cada casilla; 255 donde no se llega."""
        libre = self.cuadricula()
        lejos = bytearray(b'\xff' * len(libre))
        cola = []
        for x, y in origenes:
            lejos[y * ANCHO + x] = 0
            cola.append(y * ANCHO + x)
        for actual in cola:
            d = lejos[actual] + 1
            if d > maximo:
                break
            for salto in SALTOS:
                otra = actual + salto
                if 0 <= otra < len(libre) and libre[otra] and lejos[otra] == 255:
                    lejos[otra] = d
                    cola.append(otra)
        return lejos, cola

    def mejor_escape(self):
        de_ellos, _ = self.distancias([(int(g.x), int(g.y)) for g in self.p.guardias], 60)
        mios, alcanzables = self.distancias([self.aqui()], 26)
        mejor = alcanzables[0]
        mejor_nota = -1000
        for i in alcanzables:
            suya = min(60, de_ellos[i])
            ventaja = suya - mios[i]
            nota = suya * 2 - mios[i] * 0.5 + min(ventaja, 6)
            if ventaja > 0 and nota > mejor_nota:
                mejor_nota = nota
                mejor = i
        return self.camino((mejor % ANCHO, mejor // ANCHO), lambda i: de_ellos[i] <= 1) or [self.aqui()]


class Grupo:
    """De 1 a 4 bots en la misma partida, cada uno con su vista."""

    def __init__(self, partida, ruta):
        self.p = partida
        self.bots = [Bot(partida.vista(i), ruta, True, self) for i in range(4) if partida.vista(i)]

    def jugar(self, dias):
        """Juega hasta que todos ganen o hasta que pasen `dias`. Devuelve True si escaparon todos."""
        while not self.p.terminada and self.p.dia <= dias:
            self.cuadro()
        return self.p.terminada

    def cuadro(self):
        mandos = [QUIETO] * 4
        for bot in self.bots:
            if bot.p.estado != 'libre':
                mandos[bot.p.yo] = bot.decidir()
        self.p.actualizar_todos(DT, mandos)
        for bot in self.bots:
            bot.p.tomar_eventos()
