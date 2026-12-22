# Medidas compartidas: donde vive la repisa navidena dentro de la sala (pared derecha) y como la recorre la camara.
import math
ESCN, PARED_X, YC, ZREP = 1.15, 2.85, -1.95, .98      # escala, cara interior de la pared derecha, centro de la repisa en y, altura de la cubierta
X0 = PARED_X - .42 * ESCN                             # la pared de la escena navidena esta en y=.42 local
SALE, LLEGA, FIN = 584, 696, 770
def mundo(x, y, z): return (X0 + y * ESCN, YC - x * ESCN, ZREP + z * ESCN)     # local navidad -> sala
def suave(u): u = min(max(u, 0), 1); return u * u * u * (u * (6 * u - 15) + 10)
