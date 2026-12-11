import os
import time
import pygame
from grafos import (
    grafoMalla,
    grafoErdosRenyi,
    grafoGilbert,
    grafoGeografico,
    grafoBarabasiAlbert,
    grafoDorogovtsevMendes,
)

ANCHO, ALTO = 1280, 800

CONFIGURACIONES = [
    ("Malla_100", lambda: grafoMalla(10, 10)),
    ("Malla_500", lambda: grafoMalla(25, 20)),
    ("ErdosRenyi_100", lambda: grafoErdosRenyi(100, 220)),
    ("ErdosRenyi_500", lambda: grafoErdosRenyi(500, 1100)),
    ("Gilbert_100", lambda: grafoGilbert(100, 0.045)),
    ("Gilbert_500", lambda: grafoGilbert(500, 0.009)),
    ("Geografico_100", lambda: grafoGeografico(100, 0.18)),
    ("Geografico_500", lambda: grafoGeografico(500, 0.085)),
    ("BarabasiAlbert_100", lambda: grafoBarabasiAlbert(100, 3)),
    ("BarabasiAlbert_500", lambda: grafoBarabasiAlbert(500, 3)),
    ("DorogovtsevMendes_100", lambda: grafoDorogovtsevMendes(100)),
    ("DorogovtsevMendes_500", lambda: grafoDorogovtsevMendes(500)),
]


def visualizar():
    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Force-Directed: Fruchterman-Reingold vs Barnes-Hut")
    reloj = pygame.time.Clock()
    fuente = pygame.font.SysFont("Consolas", 16)

    os.makedirs("capturas", exist_ok=True)

    idx_config = 0
    algoritmo = "FR"  # "FR" = Fruchterman-Reingold O(n^2), "BH" = Barnes-Hut O(n log n)
    pausado = False
    iteracion = 0
    ms_paso = 0.0

    def cargar_grafo():
        nonlocal iteracion, ms_paso
        nombre, generador = CONFIGURACIONES[idx_config]
        g = generador()
        g.inicializar_posiciones(ANCHO, ALTO)
        iteracion = 0
        ms_paso = 0.0
        return nombre, g

    nombre_grafo, grafo = cargar_grafo()

    ejecutando = True
    while ejecutando:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                ejecutando = False
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    ejecutando = False
                elif evento.key == pygame.K_SPACE:
                    pausado = not pausado
                elif evento.key == pygame.K_r:
                    grafo.inicializar_posiciones(ANCHO, ALTO)
                    iteracion = 0
                elif evento.key == pygame.K_TAB:
                    algoritmo = "BH" if algoritmo == "FR" else "FR"
                    grafo.inicializar_posiciones(ANCHO, ALTO)
                    iteracion = 0
                elif evento.key == pygame.K_RIGHT:
                    idx_config = (idx_config + 1) % len(CONFIGURACIONES)
                    nombre_grafo, grafo = cargar_grafo()
                elif evento.key == pygame.K_LEFT:
                    idx_config = (idx_config - 1) % len(CONFIGURACIONES)
                    nombre_grafo, grafo = cargar_grafo()
                elif evento.key == pygame.K_s:
                    ruta = os.path.join("capturas", f"{nombre_grafo}_{algoritmo}.png")
                    pygame.image.save(pantalla, ruta)
                    print(f"Captura guardada en: {ruta}")

        if not pausado:
            t0 = time.perf_counter()
            if algoritmo == "FR":
                activo = grafo.paso_fruchterman_reingold(ANCHO, ALTO)
            else:
                activo = grafo.paso_barnes_hut(ANCHO, ALTO)
            if activo:
                ms_paso = (time.perf_counter() - t0) * 1000.0
                iteracion += 1

        pantalla.fill((18, 20, 26))

        for arista in grafo.aristas:
            pygame.draw.line(
                pantalla,
                (70, 82, 102),
                (int(arista.origen.x), int(arista.origen.y)),
                (int(arista.destino.x), int(arista.destino.y)),
                1,
            )

        radio = 4 if len(grafo.nodos) <= 100 else 3
        for nodo in grafo.nodos.values():
            pygame.draw.circle(pantalla, (92, 184, 255), (int(nodo.x), int(nodo.y)), radio)

        nombre_alg = "Fruchterman-Reingold O(n^2)" if algoritmo == "FR" else "Barnes-Hut O(n log n)"
        hud_1 = f"Grafo: {nombre_grafo} ({len(grafo.nodos)} nodos, {len(grafo.aristas)} aristas) | Algoritmo: {nombre_alg}"
        hud_2 = f"Iteración: {iteracion} | Tiempo/paso: {ms_paso:.2f} ms | Temp: {grafo.temperatura:.2f}"
        hud_3 = "Controles: [TAB] Algoritmo | [<- / ->] Grafo | [R] Reiniciar | [ESPACIO] Pausa | [S] Captura PNG"

        pantalla.blit(fuente.render(hud_1, True, (235, 240, 245)), (15, 12))
        pantalla.blit(fuente.render(hud_2, True, (130, 230, 170)), (15, 34))
        pantalla.blit(fuente.render(hud_3, True, (170, 180, 195)), (15, ALTO - 28))

        pygame.display.flip()
        reloj.tick(60)

    pygame.quit()


if __name__ == "__main__":
    visualizar()