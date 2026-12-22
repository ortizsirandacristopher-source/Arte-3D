# Recorrido de camara compartido por las dos escenas del cierre. En UNE (604-610) ambas ven la MISMA zona de la misma cortina a la misma escala: ahi se funden.
import math
SALE, INI, UNE, LLEGA, FIN = 584, 604, (604, 610), 696, 770
XU, ZU, DU = -.725, .95, .52            # punto de la cortina (coordenadas de la escena navidena) y distancia de camara en la union
VX = .0045                              # avance lateral por cuadro en la union
CY = .38                                # plano medio de la cortina
def suave(u): u = min(max(u, 0), 1); return u * u * u * (u * (6 * u - 15) + 10)
def x_union(f): return XU + VX * (f - 607)
def camara_navidad(f, p1, rx1, foco1):
    u = suave((f - 606) / (LLEGA - 606)); w = min(max((f - 606) / (LLEGA - 606), 0), 1)
    x = x_union(f) if f <= 606 else x_union(606) + (p1[0] - x_union(606)) * u + VX * (LLEGA - 606) * w * (1 - w) ** 4
    y0 = CY - DU; y = y0 + (p1[1] - y0) * u; z = ZU + (p1[2] - ZU) * u; rx = math.pi / 2 + (rx1 - math.pi / 2) * u
    return (x, y, z), rx, DU + (foco1 - DU) * u
