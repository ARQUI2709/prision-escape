"""La cárcel: lo que comparten todos los jugadores de una partida."""
from juego.datos.mapa_patio4 import LITERAS
from juego.datos.objetos import CASILLAS_ESCONDITE
from juego.nucleo.azar import Azar
from juego.nucleo.botin import Botin
from juego.nucleo.guardias import crear_guardias
from juego.nucleo.inventario import Inventario
from juego.nucleo.mapa import Mapa
from juego.nucleo.presos import crear_presos
from juego.nucleo.reglas import CASILLAS_POR_COMPANERO
from juego.nucleo.rutas import Rutas
from juego.nucleo.rutina import Rutina
from juego.nucleo.tunel import Tunel

SEMILLAS_ROSTROS = 1000000
CON_SEGUNDA_LITERA = 3          # desde cuántos jugadores hace falta


class Carcel:
    def __init__(self, semilla: int = 1):
        self.azar = Azar(semilla)
        self.semilla_rostros = semilla % SEMILLAS_ROSTROS     # de aquí salen las caras de presos y guardias
        self.dia = 1
        self.segundos = 0.0             # los que lleva andando esta partida desde que se abrió
        self.rutina = Rutina()
        self.mapa = Mapa()
        self.rutas = Rutas()
        self.tunel = Tunel()
        self.guardias = crear_guardias()
        self.presos = crear_presos()
        self.botin = Botin(self.azar)
        self.escondite = Inventario(CASILLAS_ESCONDITE)
        self.reflectores = []
        self.charlas = {}               # siguiente frase de cada persona
        self.jugadores = []             # los que están en la partida, por orden de puesto

    def acomodar(self, jugadores: list):
        """Cambió el grupo: ajusta las literas y el espacio del escondite, sin botar nada."""
        self.jugadores = jugadores
        cuantos = len(jugadores)
        self.escondite.capacidad = max(CASILLAS_ESCONDITE + CASILLAS_POR_COMPANERO * (cuantos - 1),
                                       len(self.escondite.casillas))
        self.mapa.poner_litera(cuantos >= CON_SEGUNDA_LITERA)
        for jugador in jugadores:
            if self.mapa.pisa_litera(jugador.x, jugador.y):
                jugador.colocar(LITERAS[1][0] - 0.5, jugador.y)

    def cama_de(self, jugador) -> tuple:
        """(x, y, nivel) de su cama: dos jugadores por litera, por orden de puesto."""
        orden = self.jugadores.index(jugador)
        x, y = LITERAS[orden // 2]
        return x, y, orden % 2
