<div align="center">

# Herramientas para Blender

**Scripts de Python nacidos de proyectos reales**

[Ejemplo de uso](#ejemplo-render-que-se-puede-retomar) · [Arte 3D](../README.md) · [Portafolio](https://github.com/ortizsirandacristopher-source/ortizsirandacristopher-source)

</div>

Scripts de Python que salieron de los proyectos de este repositorio. Probados en Blender 5.3.

| Script | Para qué sirve |
|---|---|
| [`fisica_perfume.py`](fisica_perfume.py) | Vidrio, líquido y nivel de llenado para frascos. Calcula el menisco y el color según la profundidad. |
| [`superficie_sdf.py`](superficie_sdf.py) | Une formas simples en una sola malla orgánica y suave. Es la base del monito. |
| [`cabello_sobre_malla.py`](cabello_sobre_malla.py) | Crea pelo peinado por zonas y lo ancla a la piel con Geometry Nodes, para que siga la animación. |
| [`render_reanudable.py`](render_reanudable.py) | Renderiza una secuencia, salta los cuadros ya hechos y se detiene si faltan texturas. |
| [`guardia_memoria.sh`](guardia_memoria.sh) | Vigila la memoria durante un render largo y lo detiene antes de que el equipo se congele. Para Linux. |

`cabello_sobre_malla.py` está escrito para el esqueleto y los nombres del monito: úsalo como referencia y adáptalo a tu personaje. Los demás son de uso general.

## Ejemplo: render que se puede retomar

```bash
blender -b escena.blend -P render_reanudable.py -- carpeta 100 256 1 600 1 1
#                                                  salida   %  samples  inicio fin paso desenfoque
```

Si se interrumpe, repite el mismo comando y sigue donde se quedó. Usa una tarjeta NVIDIA compatible con OptiX.

---

<div align="center">

[Arte 3D](../README.md) · [Portafolio](https://github.com/ortizsirandacristopher-source/ortizsirandacristopher-source)

</div>
