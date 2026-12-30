"""Valores de las reglas (la tabla explicada está en docs/ARQUITECTURA.md)."""

# Jugador
DT_MAXIMO = 0.05
ZONA_MUERTA = 0.15              # el joystick por debajo de esto no mueve
VELOCIDAD = 5.0
VELOCIDAD_CANSADO = 3.4
ENERGIA_CANSADO = 10            # por debajo de este valor camina lento
GASTO_CAMINAR = 0.10
PASOS_POR_CASILLA = 2.0
ENERGIA_AMANECER = 15
ENERGIA_CALABOZO = 60
ENERGIA_COMIDA = 35

# Guardias
VELOCIDAD_PATRULLA = 2.4
VELOCIDAD_PERSECUCION = 4.5
PAUSA_PATRULLA = 1.5
RANGO_DIA = 6.5
RANGO_OSCURO = 5.0
MEDIO_ANGULO = 50               # grados
DISTANCIA_CERCA = 1.2           # más cerca que esto lo notan de espaldas
DISTANCIA_CAPTURA = 0.75
DISTANCIA_REFUERZO = 16
SEGUNDOS_REACCION = 0.8         # grita «¡alto ahí!» antes de echar a correr
SEGUNDOS_SIN_VERLO = 7
SEGUNDOS_INTUICION = 0.3        # tras perderlo de vista todavía saben hacia dónde dobló
SEGUNDOS_CURIOSIDAD = 1.0       # cuánto se queda mirando después de dejar de verlo
DISTANCIA_RONDA = 3

# Sospecha
SOSPECHA_VISTO = {'ok': 0, 'fuera': 16, 'ajena': 14, 'prohibido': 45, 'noche': 90}
SOSPECHA_REFLECTOR = 90
BAJADA_OK = 2.5
BAJADA_SIN_VER = 0.8
SOSPECHA_ESCULCAR = 30
SOSPECHA_TRAS_PERSECUCION = 60
SOSPECHA_REQUISA_HUECO = 60
SOSPECHA_REQUISA_MUNECO = 30
SOSPECHA_CORTES = 20
ALIVIO_CUOTA = 15
SEGUNDOS_EN_SITIO = 2
ZONAS_PROHIBIDAS = ('guardias', 'cocina', 'tierra', 'calabozo', 'afuera')

# Acciones: segundos que tardan. Las que no están aquí son inmediatas.
DURACION = {'esculcar': 0.9, 'ganzua': 2.5, 'cortar': 3.0, 'picar': 1.5, 'cavar': 1.6, 'trabajar': 3.0}
ACTOS_ILEGALES = ('picar', 'cortar', 'ganzua', 'bajar')     # a la vista, sospecha al máximo
MARGEN_CANCELAR = 0.25          # mover el joystick cancela solo pasado este tiempo
GASTO_PICAR = 3
GASTO_CAVAR = 5
GASTO_CORTAR = 6
GASTO_TRABAJAR = 3
GOLPES_HUECO = 3
ALCANCE_HABLAR = 1.5
ALCANCE_ESCONDITE = 2.0
ALCANCE_TIENDA = 3.0
ACTIVIDADES_TIENDA = ('patio', 'libre')
MAXIMO_ACCIONES = 3

# Cooperativo
CASILLAS_POR_COMPANERO = 4      # espacio extra en el escondite por cada jugador de más
LARGO_NOMBRE = 12
PAUSA_SIN_NADIE = 2.0           # segundos entre que cae el último y amanece

# Puntaje
PUNTAJE_BASE = 2000
PUNTAJE_POR_DIA = 150
PUNTAJE_POR_CALABOZO = 200
PUNTAJE_MINIMO = 100

# Rendimiento
CASILLAS_POR_CUADRO = 400
