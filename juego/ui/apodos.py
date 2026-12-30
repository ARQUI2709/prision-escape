"""El nombre de cada compañero, flotando sobre su cabeza. Si está fuera de la pantalla, se queda en el borde más cercano."""
from juego.ui.navegador import documento

ALTURA = 1.85               # casillas sobre el piso
BORDE = 34                  # píxeles CSS que se dejan a los lados


class Apodos:
    def __init__(self, padre, escena):
        self.escena = escena
        self.nodo = documento.createElement('div')
        self.nodo.id = 'apodos'
        padre.insertBefore(self.nodo, padre.firstChild)
        self.placas = {}            # puesto: [nodo, nombre, clase]

    def vaciar(self):
        for i in list(self.placas):
            self.placas.pop(i)[0].remove()

    def _placa(self, otro) -> list:
        placa = self.placas.get(otro.i)
        if placa is None:
            nodo = documento.createElement('b')
            self.nodo.appendChild(nodo)
            placa = self.placas[otro.i] = [nodo, '', '']
        if placa[1] != otro.nombre:
            placa[1] = otro.nombre
            placa[0].textContent = otro.nombre
        return placa

    def actualizar(self, companeros: list, seguido, ancho: float, alto: float, margenes: tuple):
        """`seguido`: a quien sigue la cámara; solo se nombran los que están en su mismo nivel."""
        arriba, _, abajo, _ = margenes
        for i in list(self.placas):
            if i not in [otro.i for otro in companeros]:
                self.placas.pop(i)[0].remove()
        for otro in companeros:
            placa = self._placa(otro)
            clase = 'j%d' % (otro.i + 1)
            if otro.capa != seguido.capa or otro.estado == 'libre':
                clase += ' oculto'
            else:
                punto = self.escena.pantalla(otro.x, ALTURA, otro.y)
                x, y = punto[0], punto[1]
                dentro_x = max(BORDE, min(ancho - BORDE, x))
                dentro_y = max(arriba + 14, min(alto - abajo, y))
                if dentro_x != x or dentro_y != y:
                    clase += ' lejos'
                placa[0].style.transform = 'translate(%dpx,%dpx) translate(-50%%,-100%%)' % (dentro_x, dentro_y)
            if clase != placa[2]:
                placa[2] = clase
                placa[0].className = clase
