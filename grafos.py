import random
import math
import pygame


class Nodo:
    def __init__(self, id_nodo, x=0.0, y=0.0):
        self.id = id_nodo
        self.x = x
        self.y = y

    def __str__(self):
        return str(self.id)


class Arista:
    def __init__(self, origen, destino, dirigido=False):
        self.origen = origen
        self.destino = destino
        self.dirigido = dirigido

    def __str__(self):
        conector = "->" if self.dirigido else "--"
        return f"{self.origen.id} {conector} {self.destino.id}"


class QuadTree:
    """Árbol cuaternario para aproximación de fuerzas de repulsión en O(n log n)."""
    def __init__(self, x, y, ancho, alto):
        self.x = x
        self.y = y
        self.ancho = ancho
        self.alto = alto
        self.masa = 0
        self.cx = 0.0
        self.cy = 0.0
        self.nodo = None
        self.dividido = False
        self.noroeste = None
        self.noreste = None
        self.suroeste = None
        self.sureste = None

    def contiene(self, nodo):
        return (self.x <= nodo.x < self.x + self.ancho and
                self.y <= nodo.y < self.y + self.alto)

    def subdividir(self):
        mitad_w = self.ancho / 2.0
        mitad_h = self.alto / 2.0
        self.noroeste = QuadTree(self.x, self.y, mitad_w, mitad_h)
        self.noreste = QuadTree(self.x + mitad_w, self.y, mitad_w, mitad_h)
        self.suroeste = QuadTree(self.x, self.y + mitad_h, mitad_w, mitad_h)
        self.sureste = QuadTree(self.x + mitad_w, self.y + mitad_h, mitad_w, mitad_h)
        self.dividido = True

    def insertar(self, nodo, profundidad=0):
        if not self.contiene(nodo):
            return False

        if profundidad > 25:
            total_masa = self.masa + 1
            self.cx = (self.cx * self.masa + nodo.x) / total_masa
            self.cy = (self.cy * self.masa + nodo.y) / total_masa
            self.masa = total_masa
            return True

        if self.masa == 0:
            self.nodo = nodo
            self.cx = nodo.x
            self.cy = nodo.y
            self.masa = 1
            return True

        total_masa = self.masa + 1
        self.cx = (self.cx * self.masa + nodo.x) / total_masa
        self.cy = (self.cy * self.masa + nodo.y) / total_masa
        self.masa = total_masa

        if not self.dividido:
            self.subdividir()
            nodo_existente = self.nodo
            self.nodo = None
            self._insertar_en_hijos(nodo_existente, profundidad + 1)

        self._insertar_en_hijos(nodo, profundidad + 1)
        return True

    def _insertar_en_hijos(self, nodo, profundidad):
        if self.noroeste.insertar(nodo, profundidad): return
        if self.noreste.insertar(nodo, profundidad): return
        if self.suroeste.insertar(nodo, profundidad): return
        if self.sureste.insertar(nodo, profundidad): return

    def calcular_repulsion(self, nodo, k, theta=0.7):
        if self.masa == 0 or (not self.dividido and self.nodo is nodo):
            return 0.0, 0.0

        dx = nodo.x - self.cx
        dy = nodo.y - self.cy
        dist = math.hypot(dx, dy)
        if dist < 1e-4:
            dx = random.uniform(-0.1, 0.1)
            dy = random.uniform(-0.1, 0.1)
            dist = math.hypot(dx, dy)

        s = max(self.ancho, self.alto)

        if not self.dividido or (s / dist) < theta:
            fuerza = self.masa * (k * k) / dist
            return (dx / dist) * fuerza, (dy / dist) * fuerza

        fx_total, fy_total = 0.0, 0.0
        for hijo in (self.noroeste, self.noreste, self.suroeste, self.sureste):
            fx, fy = hijo.calcular_repulsion(nodo, k, theta)
            fx_total += fx
            fy_total += fy
        return fx_total, fy_total


class Grafo:
    def __init__(self, dirigido=False):
        self.nodos = {}
        self.aristas = []
        self.dirigido = dirigido
        self.temperatura = 100.0

    def agregar_nodo(self, id_nodo, x=0.0, y=0.0):
        if id_nodo not in self.nodos:
            self.nodos[id_nodo] = Nodo(id_nodo, x, y)

    def agregar_arista(self, id_origen, id_destino):
        if id_origen not in self.nodos:
            self.agregar_nodo(id_origen)
        if id_destino not in self.nodos:
            self.agregar_nodo(id_destino)

        nodo_origen = self.nodos[id_origen]
        nodo_destino = self.nodos[id_destino]

        self.aristas.append(Arista(nodo_origen, nodo_destino, self.dirigido))

    def guardar_graphviz(self, nombre_archivo):
        tipo_grafo = "digraph" if self.dirigido else "graph"
        conector = "->" if self.dirigido else "--"

        with open(nombre_archivo, 'w') as f:
            f.write(f"{tipo_grafo} G {{\n")
            for arista in self.aristas:
                f.write(f"    {arista.origen.id} {conector} {arista.destino.id};\n")
            f.write("}\n")

    def inicializar_posiciones(self, ancho, alto, margen=60):
        for nodo in self.nodos.values():
            nodo.x = random.uniform(margen, ancho - margen)
            nodo.y = random.uniform(margen, alto - margen)
        self.temperatura = min(ancho, alto) / 8.0

    def paso_fruchterman_reingold(self, ancho, alto, C=0.45, enfriamiento=0.985, margen=40):
        nodos_lista = list(self.nodos.values())
        n = len(nodos_lista)
        if n == 0 or self.temperatura < 0.05:
            return False

        area = (ancho - 2 * margen) * (alto - 2 * margen)
        k = C * math.sqrt(area / n)
        disp = {nodo.id: [0.0, 0.0] for nodo in nodos_lista}

        for i in range(n):
            v = nodos_lista[i]
            for j in range(i + 1, n):
                u = nodos_lista[j]
                dx = v.x - u.x
                dy = v.y - u.y
                dist = math.hypot(dx, dy)
                if dist < 1e-4:
                    dx = random.uniform(-0.1, 0.1)
                    dy = random.uniform(-0.1, 0.1)
                    dist = math.hypot(dx, dy)

                f_rep = (k * k) / dist
                rx = (dx / dist) * f_rep
                ry = (dy / dist) * f_rep

                disp[v.id][0] += rx
                disp[v.id][1] += ry
                disp[u.id][0] -= rx
                disp[u.id][1] -= ry

        for arista in self.aristas:
            v = arista.origen
            u = arista.destino
            if v.id == u.id:
                continue
            dx = v.x - u.x
            dy = v.y - u.y
            dist = math.hypot(dx, dy)
            if dist < 1e-4:
                continue

            f_atr = (dist * dist) / k
            ax = (dx / dist) * f_atr
            ay = (dy / dist) * f_atr

            disp[v.id][0] -= ax
            disp[v.id][1] -= ay
            disp[u.id][0] += ax
            disp[u.id][1] += ay

        for v in nodos_lista:
            dx, dy = disp[v.id]
            dist = math.hypot(dx, dy)
            if dist > 0:
                paso = min(dist, self.temperatura)
                v.x += (dx / dist) * paso
                v.y += (dy / dist) * paso

            v.x = max(margen, min(ancho - margen, v.x))
            v.y = max(margen, min(alto - margen, v.y))

        self.temperatura *= enfriamiento
        return True

    def paso_barnes_hut(self, ancho, alto, C=0.45, theta=0.7, enfriamiento=0.985, margen=40):
        nodos_lista = list(self.nodos.values())
        n = len(nodos_lista)
        if n == 0 or self.temperatura < 0.05:
            return False

        area = (ancho - 2 * margen) * (alto - 2 * margen)
        k = C * math.sqrt(area / n)
        disp = {nodo.id: [0.0, 0.0] for nodo in nodos_lista}

        min_x = min(nodo.x for nodo in nodos_lista) - 1.0
        min_y = min(nodo.y for nodo in nodos_lista) - 1.0
        max_x = max(nodo.x for nodo in nodos_lista) + 1.0
        max_y = max(nodo.y for nodo in nodos_lista) + 1.0
        lado = max(max_x - min_x, max_y - min_y)

        raiz_qt = QuadTree(min_x, min_y, lado, lado)
        for nodo in nodos_lista:
            raiz_qt.insertar(nodo)

        for v in nodos_lista:
            rx, ry = raiz_qt.calcular_repulsion(v, k, theta)
            disp[v.id][0] += rx
            disp[v.id][1] += ry

        for arista in self.aristas:
            v = arista.origen
            u = arista.destino
            if v.id == u.id:
                continue
            dx = v.x - u.x
            dy = v.y - u.y
            dist = math.hypot(dx, dy)
            if dist < 1e-4:
                continue

            f_atr = (dist * dist) / k
            ax = (dx / dist) * f_atr
            ay = (dy / dist) * f_atr

            disp[v.id][0] -= ax
            disp[v.id][1] -= ay
            disp[u.id][0] += ax
            disp[u.id][1] += ay

        for v in nodos_lista:
            dx, dy = disp[v.id]
            dist = math.hypot(dx, dy)
            if dist > 0:
                paso = min(dist, self.temperatura)
                v.x += (dx / dist) * paso
                v.y += (dy / dist) * paso

            v.x = max(margen, min(ancho - margen, v.x))
            v.y = max(margen, min(alto - margen, v.y))

        self.temperatura *= enfriamiento
        return True


def grafoMalla(m, n, dirigido=False):
    g = Grafo(dirigido)
    for i in range(m):
        for j in range(n):
            g.agregar_nodo(f"n_{i}_{j}")

    for i in range(m):
        for j in range(n):
            origen = f"n_{i}_{j}"
            if i < m - 1:
                g.agregar_arista(origen, f"n_{i+1}_{j}")
            if j < n - 1:
                g.agregar_arista(origen, f"n_{i}_{j+1}")
    return g


def grafoErdosRenyi(n, m, dirigido=False):
    g = Grafo(dirigido)
    for i in range(n):
        g.agregar_nodo(str(i))

    aristas_creadas = set()
    while len(aristas_creadas) < m:
        u = random.randint(0, n - 1)
        v = random.randint(0, n - 1)
        if u != v:
            arista = tuple(sorted([u, v])) if not dirigido else (u, v)
            if arista not in aristas_creadas:
                aristas_creadas.add(arista)
                g.agregar_arista(str(u), str(v))
    return g


def grafoGilbert(n, p, dirigido=False):
    g = Grafo(dirigido)
    for i in range(n):
        g.agregar_nodo(str(i))

    for u in range(n):
        for v in range(n):
            if u != v and (dirigido or u < v):
                if random.random() < p:
                    g.agregar_arista(str(u), str(v))
    return g


def grafoGeografico(n, r, dirigido=False):
    g = Grafo(dirigido)
    for i in range(n):
        g.agregar_nodo(str(i), x=random.random(), y=random.random())

    nodos_lista = list(g.nodos.values())
    for i in range(n):
        for j in range(i + 1, n):
            nodo1 = nodos_lista[i]
            nodo2 = nodos_lista[j]
            distancia = math.sqrt((nodo1.x - nodo2.x) ** 2 + (nodo1.y - nodo2.y) ** 2)
            if distancia <= r:
                g.agregar_arista(nodo1.id, nodo2.id)
                if dirigido:
                    g.agregar_arista(nodo2.id, nodo1.id)
    return g


def grafoBarabasiAlbert(n, d, dirigido=False):
    g = Grafo(dirigido)
    for i in range(d):
        g.agregar_nodo(str(i))

    for i in range(d):
        for j in range(i + 1, d):
            g.agregar_arista(str(i), str(j))
            if dirigido:
                g.agregar_arista(str(j), str(i))

    grados = []
    for arista in g.aristas:
        grados.append(arista.origen.id)
        grados.append(arista.destino.id)

    for i in range(d, n):
        nodo_nuevo = str(i)
        g.agregar_nodo(nodo_nuevo)
        objetivos = set()
        while len(objetivos) < d and len(grados) > 0:
            candidato = random.choice(grados)
            if candidato != nodo_nuevo:
                objetivos.add(candidato)

        for obj in objetivos:
            g.agregar_arista(nodo_nuevo, obj)
            grados.append(nodo_nuevo)
            grados.append(obj)
    return g


def grafoDorogovtsevMendes(n, dirigido=False):
    g = Grafo(dirigido)
    for i in range(3):
        g.agregar_nodo(str(i))

    g.agregar_arista("0", "1")
    g.agregar_arista("1", "2")
    g.agregar_arista("2", "0")

    for i in range(3, n):
        nodo_nuevo = str(i)
        g.agregar_nodo(nodo_nuevo)
        arista_elegida = random.choice(g.aristas)
        g.agregar_arista(nodo_nuevo, arista_elegida.origen.id)
        g.agregar_arista(nodo_nuevo, arista_elegida.destino.id)
    return g
    