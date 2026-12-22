<div align="center">

# Vintage Radio

**Comercial animado de un perfume, en vertical**

[La sala](#la-sala) · [Cómo está hecho](#cómo-está-hecho) · [Código](codigo)

</div>

<p align="center"><img src="imagenes/presentacion.jpg" width="420" alt="Monito señalando a la cámara con el frasco"></p>

| Ficha | |
|---|---|
| **Formato** | 1080×1920, 30 cuadros por segundo |
| **Duración** | 25.7 segundos, 770 cuadros |
| **Render** | Cycles, 256 samples |
| **Programa** | Blender 5.3 y Python |
| **Estado** | Render final en proceso |

Comercial vertical para redes sociales. Un monito enciende un radio antiguo, descubre un perfume, lo huele, se lo pone y te lo ofrece. Al guiñar el ojo, la cámara gira y muestra toda la colección frente a una ventana nevada.

> **En proceso:** el render final está en marcha. El video se publicará aquí al terminar la edición.

| Enciende el radio | Presenta el perfume | La colección |
|:---:|:---:|:---:|
| <img src="imagenes/radio.jpg" width="260" alt="Monito junto a un radio antiguo"> | <img src="imagenes/presentacion.jpg" width="260" alt="Monito señalando a la cámara con el frasco"> | <img src="imagenes/coleccion.jpg" width="260" alt="Colección de perfumes frente a una ventana nevada"> |

## La sala

Un solo cuarto: chimenea, librero, sillón, radio y, en la pared derecha, la repisa con los perfumes. Así la última toma va del personaje a la colección sin cortes.

| Primera versión de la sala | Pared del recorrido |
|:---:|:---:|
| <img src="imagenes/sala.jpg" width="320" alt="Vista general de la sala con chimenea"> | <img src="imagenes/recorrido.jpg" width="320" alt="Pared con corona navideña, candelabros y banca"> |

## Cómo está hecho

Casi todo se construye con código: así un cambio en el guion no obliga a rehacer la escena a mano.

1. [`cara_v4.py`](codigo/cara_v4.py), [`cuerpo_v4.py`](codigo/cuerpo_v4.py) y [`ropa_v4.py`](codigo/ropa_v4.py) crean al personaje.
2. [`casa_v4.py`](codigo/casa_v4.py) construye la sala pieza por pieza: ladrillos, duela, muebles y ventana.
3. [`escenas_v4.py`](codigo/escenas_v4.py) es el guion: poses, gestos y cámara de cada momento.
4. [`animar_v4.py`](codigo/animar_v4.py) convierte ese guion en movimiento y calcula brazos y piernas.
5. [`cobija_sim.py`](codigo/cobija_sim.py) simula la cobija como tela.
6. [`navidad_v4.py`](codigo/navidad_v4.py) hace caminar a las personas y caer la nieve detrás de la ventana.
7. [`cierre_v5.py`](codigo/cierre_v5.py) integra la repisa en la sala y mueve la cámara en la toma final.

El código se comparte como muestra del proceso. No funciona por sí solo, porque los modelos, las texturas y el logo no están incluidos.

---

<div align="center">

[Personaje](../../Personajes/Monito-Sierax) · [Arte 3D](../../README.md) · [Portafolio](https://github.com/ortizsirandacristopher-source/ortizsirandacristopher-source)

</div>
