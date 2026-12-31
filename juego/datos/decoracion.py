"""Dónde va cada decoración. Los modelos están en herramientas/arte3d/decoracion.py.

Cada fila es (modelo, x, y, giro). El número entero es el centro de la casilla y los decimales corren el modelo: 8.5 es el
borde entre la casilla 8 y la 9. Giro en grados: 0 mira al sur, 90 al este, 180 al norte, 270 al oeste.
"""

# Pegadas a un muro: (x, y) es la casilla del muro, y el giro dice por cuál cara. Solo sur (0) y este (90): las que se ven.
DE_MURO = (
    # celdas del norte: Don Efraín, El Mono, Pecas y La Muela
    ('altar', 7.1, 7, 0), ('ventana_matera', 7.98, 7, 0), ('fotos', 9, 7, 0), ('espejo', 5, 10, 90),
    ('grafiti_mama', 12, 7, 0), ('ventana', 13, 7, 0), ('toalla', 14, 7, 0), ('espejo', 10, 10, 90),
    ('grafiti_sol', 17, 7, 0), ('ventana', 18, 7, 0), ('rayitas', 19, 7, 0), ('espejo', 15, 10, 90),
    ('calendario', 22, 7, 0), ('ventana_matera', 23, 7, 0), ('repisa_radio', 24, 7, 0), ('espejo', 20, 10, 90),
    # celdas del sur: El Ñato, Chucho, la propia y Tuto
    ('grafiti_monigotes', 7, 15, 0), ('bandera', 9, 15, 0), ('espejo', 5, 18, 90),
    ('calendario', 12, 15, 0), ('repisa_radio', 14, 15, 0), ('espejo', 10, 18, 90),
    ('calendario', 16.1, 15, 0), ('fotos', 17, 15, 0), ('rayitas', 19, 15, 0), ('espejo', 15, 18, 90),
    ('se_busca', 22, 15, 0), ('toalla_azul', 24, 15, 0), ('espejo', 20, 18, 90),
    # cuarto de guardias
    ('retrato', 28, 7, 0), ('aplique', 29, 7, 0), ('reloj', 30.2, 7, 0), ('cartelera', 32, 7, 0),
    ('dardos', 25, 9.2, 90), ('ventilador', 25, 10.2, 90),
    # calabozo
    ('ventana', 35.1, 7, 0), ('rayitas', 36.4, 7, 0), ('rayitas', 37.6, 7, 0), ('espejo', 39, 7, 0), ('remiendo_1', 33, 10, 90),
    # pasillo
    ('altar', 5, 13, 90), ('aviso_fugarse', 6.2, 11, 0), ('aplique', 7.2, 11, 0), ('numero_1', 8.9, 11, 0),
    ('remiendo_2', 10.4, 11, 0), ('extintor', 12, 11, 0), ('numero_2', 13.9, 11, 0), ('cartelera', 15.4, 11, 0),
    ('aplique', 17.1, 11, 0), ('numero_3', 18.9, 11, 0), ('aviso_dias', 20.2, 11, 0), ('buzon_quejas', 21.6, 11, 0),
    ('numero_4', 23.9, 11, 0), ('sirena', 24.9, 11, 0), ('aplique', 26.1, 11, 0), ('letrero_guardias', 27.5, 11, 0),
    ('fusibles', 30.2, 11, 0), ('se_busca', 31.4, 11, 0), ('camara', 32.6, 11, 0), ('aplique', 35, 11, 0),
    ('letrero_calabozo', 37.5, 11, 0), ('extintor', 39.1, 11, 0),
    # corredor central
    ('aviso_sonria', 25, 15.8, 90), ('aplique', 25, 17, 90), ('tuberia_rota', 25, 18.3, 90),
    # lavandería
    ('tuberia_llave', 30.1, 15, 0), ('letrero_lavanderia', 32, 15, 0), ('aplique', 34, 15, 0), ('toalla', 37, 15, 0),
    # corredor del sur
    ('ventana', 5, 21, 90), ('aplique', 8.5, 19, 0), ('grafiti_libertad', 10.6, 19, 0),
    ('remiendo_1', 14.6, 19, 0), ('aplique', 17.5, 19, 0), ('tuberia', 19.4, 19, 0),
    ('extintor', 22, 19, 0), ('aplique', 25, 19, 0), ('ventilador', 29.6, 19, 0), ('grafiti_mama', 31.2, 19, 0),
    ('tendedero', 33.2, 19, 0), ('aplique', 35.5, 19, 0),
    # comedor
    ('letrero_comedor', 8.2, 22, 0), ('reloj', 9.7, 22, 0), ('aplique', 13.3, 22, 0), ('menu', 15.4, 22, 0),
    ('ventana', 5, 24.2, 90), ('grafiti_sol', 5, 25.4, 90), ('ventana', 5, 26.6, 90),
    # cocina
    ('ollas', 19.5, 22, 0), ('letrero_cocina', 20.8, 22, 0), ('extintor', 18, 24.2, 90), ('repisa_radio', 18, 25.4, 90),
    # salida al patio
    ('se_busca', 24, 22.7, 90), ('bandera', 24, 24, 90), ('aviso_sonria', 24, 25.4, 90),
    # taller
    ('letrero_taller', 31.6, 22, 0), ('aplique', 35.2, 22, 0), ('siluetas', 36.4, 22, 0), ('ventilador', 37.7, 22, 0),
    ('aviso_dias', 29, 25, 90), ('extintor', 29, 26.4, 90),
    # patio
    ('grafiti_libertad', 6.4, 28, 0), ('ventana_prendida', 8.4, 28, 0), ('ventana_prendida', 10.4, 28, 0),
    ('ventana_prendida', 12.4, 28, 0), ('arco_pintado', 15.2, 28, 0), ('ventana_prendida', 17.4, 28, 0),
    ('letrero_patio4', 20.6, 28, 0), ('aviso_fugarse', 23.4, 28, 0), ('aplique', 24.9, 28, 0), ('aplique', 28.1, 28, 0),
    ('ventana_prendida', 29.6, 28, 0), ('tablero_aro', 32, 28, 0), ('ventana_prendida', 33.3, 28, 0),
    ('aviso_fiado', 34.7, 28, 0), ('camara', 39.4, 28, 0),
    # tierra de nadie: el muro por dentro y la espalda del edificio
    ('farol', 3.3, 3, 0), ('aviso_fugarse', 9, 3, 0), ('camara', 15, 3, 0), ('farol', 22, 3, 0), ('aviso_sonria', 29, 3, 0),
    ('camara', 35, 3, 0), ('farol', 41.7, 3, 0), ('aviso_fugarse', 2, 17, 90),
    ('ventana_prendida', 40, 9, 90), ('sirena', 40, 12, 90), ('camara', 40, 14.1, 90), ('ventana_prendida', 40, 17, 90),
    ('tuberia_rota', 40, 20.4, 90), ('ventana_prendida', 40, 24, 90), ('remiendo_2', 40, 26, 90),
    # el muro por fuera, del lado de la calle
    ('grafiti_mama', 43, 7, 90), ('farol', 43, 10.8, 90), ('porton_principal', 43, 13, 90), ('farol', 43, 15.2, 90),
    ('se_busca', 43, 17, 90), ('grafiti_libertad', 43, 20, 90), ('arco_pintado', 43, 24, 90),
)

# Planas, sobre casillas por donde se camina.
DE_PISO = (
    # marcas del conteo y números de las celdas del sur
    ('huellas', 8, 12, 0), ('huellas', 13, 12, 0), ('huellas', 17, 12, 0), ('huellas', 23, 12, 0),
    ('huellas', 8, 14, 180), ('huellas', 13, 14, 180), ('huellas', 18, 14, 180), ('huellas', 23, 14, 180),
    ('numero_piso_5', 9, 14, 0), ('numero_piso_6', 14, 14, 0), ('numero_piso_7', 19, 14, 0), ('numero_piso_8', 24, 14, 0),
    # adentro
    ('tapete_rayas', 8, 9.4, 90), ('tapete_redondo', 23, 9.2, 0), ('tapete_rayas', 13, 17.2, 90), ('tapete_redondo', 29, 9.6, 0),
    ('periodico', 23, 17.2, 0), ('charco_2', 38, 9.9, 0), ('desague', 36, 10, 0), ('periodico', 32.4, 13.2, 0),
    ('charco_1', 26.4, 18.2, 0), ('charco_1', 33, 17.3, 0), ('desague', 37, 17.2, 0), ('charco_2', 34.8, 17.8, 90),
    ('charco_2', 15, 20.8, 0), ('periodico', 27, 21.2, 90), ('linea_fila', 11.4, 22.9, 0),
    ('charco_2', 21.2, 24.5, 0), ('aceite', 33.2, 24.2, 0),
    ('aceite', 37, 26.7, 90),
    # patio y tierra de nadie
    ('cancha_futbol', 18.2, 33.1, 0), ('cancha_basquet', 32, 28.5, 0), ('rayuela', 38, 32.4, 0), ('charco_1', 8.2, 33, 0),
    ('charco_2', 29, 35, 0), ('desague', 27.4, 30.4, 0), ('hojas_1', 6.7, 32, 0), ('hojas_2', 13.4, 29.2, 0),
    ('hojas_2', 26.8, 35.9, 90), ('hojas_1', 38.9, 30.6, 180), ('periodico', 8.6, 36, 0), ('charco_1', 3.6, 21, 90),
    ('hojas_1', 3.6, 6, 0), ('hojas_2', 12, 5, 0), ('hojas_1', 27, 5.4, 90), ('charco_2', 41.6, 20.6, 0), ('hojas_2', 41.4, 8, 90),
    ('hojas_1', 10, 39, 0), ('charco_1', 24, 39.4, 0), ('hojas_2', 34, 39, 180),
)

# Fuera de la cárcel. La franja de 2 casillas pegada al muro y a la malla queda libre: por ahí sale el jugador. Al sur y al
# este, a menos de 5 casillas, solo cosas bajas: lo alto taparía la vista.
DE_AFUERA = (
    # el barrio del norte: la calle, la primera fila de la ladera y la segunda
    ('casa_tienda', 1, -2.2, 0), ('casa_zinc_0', 5, -2.2, 0), ('casa_plancha_0', 12.8, -2.2, 0), ('casa_terraza_0', 17.4, -2.2, 0),
    ('casa_zinc_0', 24.2, -2.2, 0),
    ('casa_terraza_1', -2.1, -5.8, 0), ('casa_plancha_1', 1.6, -5.8, 0), ('casa_zinc_1', 5.3, -5.8, 0), ('ladera_1', 9, -5.8, 0),
    ('casa_terraza_1', 12.7, -5.8, 0), ('casa_zinc_1', 16.4, -5.8, 0), ('ladera_1', 20.1, -5.8, 0), ('casa_plancha_1', 23.8, -5.8, 0),
    ('ladera_2', -2.1, -9.3, 0), ('casa_zinc_2', 1.6, -9.3, 0), ('casa_terraza_2', 5.3, -9.3, 0), ('casa_plancha_2', 9, -9.3, 0),
    ('casa_zinc_2', 12.7, -9.3, 0), ('casa_terraza_2', 16.4, -9.3, 0), ('ladera_2', 20.1, -9.3, 0),
    ('poste', 3, -0.6, 0), ('poste', 9, -0.6, 0), ('poste', 15, -0.6, 0), ('poste', 21, -0.6, 0), ('poste', 27, -0.6, 0),
    ('poste', 33, -0.6, 0), ('poste_fin', 39, -0.6, 0), ('moto', 7.4, -1, 0), ('gallina', 10.6, -0.6, 0), ('gallina', 10.2, -1.4, 90),
    ('arbusto_flor', 19.8, -0.8, 0), ('arbol_mango', 28.6, -3, 0), ('palma', 31, -1.6, 0), ('arbol', 34.8, -3.2, 0),
    ('tanque_elevado', 38, -4.5, 0), ('arbol_mango', 42.6, -2.4, 0), ('arbusto', 36.2, -0.6, 0), ('piedras', 41, -0.6, 0),
    ('arbol', 30.4, -7, 0), ('palma', 45.6, -4, 0),
    # el camino del occidente, con sus casas
    ('camino', -2.2, -2, 90), ('camino', -2.2, 2, 90), ('camino', -2.2, 6, 90), ('camino', -2.2, 10, 90), ('camino', -2.2, 14, 90),
    ('camino', -2.2, 18, 90), ('camino', -2.2, 22, 90), ('camino', -2.2, 26, 90), ('camino', -2.2, 30, 90),
    ('camino_curva', -2.2, 34, 270), ('camino', -6.2, 34, 0), ('camino', -10.2, 34, 0),
    ('casa_terraza_0', -6.2, 1, 90), ('casa_zinc_0', -6.2, 7, 90), ('casa_tienda', -6.2, 13, 90), ('casa_plancha_0', -6.2, 19, 90),
    ('casa_zinc_1', -10, 3, 90), ('casa_terraza_1', -10, 6.7, 90), ('casa_plancha_1', -10, 10.4, 90),
    ('poste', -4.3, 28, 90), ('poste', -4.3, 22, 90), ('poste', -4.3, 16, 90), ('poste', -4.3, 10, 90), ('poste', -4.3, 4, 90),
    ('poste_fin', -4.3, -2, 90), ('perro', -1.3, 17.7, 0), ('gallina', -5.4, 10.4, 90), ('moto', -4.9, 15.6, 90),
    ('arbol_mango', -6.4, 24.4, 0), ('arbol', -9.6, 16, 0), ('palma', -6.6, 28.6, 0), ('arbusto_flor', -4.8, 25.6, 0),
    ('piedras', -1.6, 38, 0), ('arbol', -5, 38.6, 0), ('vaca', -8.4, 30.4, 0), ('matorral', -1.4, 41, 0),
    # la entrada, al oriente
    ('camino', 45.5, 13, 0), ('camino', 49.5, 13, 0), ('camino', 53.5, 13, 0), ('camino', 57.5, 13, 0),
    ('bus', 53, 12.3, 0), ('paradero', 52.6, 9.8, 0), ('valla', 51.6, 17.4, 0), ('camion', 56.6, 16, 0), ('palma', 49.6, 8.4, 0),
    ('casa_zinc_0', 56.6, 7, 0), ('casa_terraza_0', 56.6, 2, 0), ('arbol', 51, 3.4, 0), ('arbusto_flor', 46.4, 10.6, 0),
    ('piedras', 46.6, 15.8, 0), ('matorral', 46.2, 8, 0), ('arbusto', 46.4, 21, 0), ('cerca', 47, 24, 0), ('cerca', 49, 24, 0),
    ('cerca', 51, 24, 0), ('cerca', 53, 24, 0), ('vaca', 48.6, 27, 0), ('vaca', 52, 29, 90), ('arbol', 55, 28, 0),
    ('matorral', 46.4, 31, 0), ('piedras', 46.8, 38, 90), ('matorral', 49, 35, 90),
    ('arbusto_flor', 51, 40, 0), ('matorral', 47.4, 42.6, 0),
    # el potrero del sur
    ('cerca', 5, 45, 0), ('cerca', 7, 45, 0), ('cerca', 9, 45, 0), ('cerca', 13, 45, 0), ('cerca', 15, 45, 0), ('cerca', 29, 45, 0),
    ('cerca', 31, 45, 0), ('cerca', 33, 45, 0), ('cerca', 35, 45, 0), ('arbusto', 2, 44.6, 0), ('piedras', 19, 44.8, 0),
    ('arbusto_flor', 23, 44.6, 0), ('matorral', 26, 44.4, 0), ('arbusto', 39, 44.6, 0), ('matorral', 14, 46.6, 90),
    ('matorral', 29, 47, 0), ('piedras', 41, 47, 180), ('vaca', 11, 47.6, 0), ('vaca', 32, 48, 90),
    ('arbol', 5, 50.5, 0), ('arbol_mango', 18, 51, 0), ('palma', 25, 50.4, 0), ('casa_zinc_0', 37, 52, 0), ('arbol', 44, 50.4, 0),
)

DECORACION = DE_MURO + DE_PISO + DE_AFUERA
