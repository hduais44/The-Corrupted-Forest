import pygame
import sys
import heapq
import math
import random
import os
import json
import threading
import time

def obtener_ruta_base():
    """Detecta si el juego corre desde Python o desde el .exe compilado y devuelve la ruta donde están."""
    if getattr(sys, 'frozen', False):
        # Si es un .exe, la base es la carpeta donde está el ejecutable
        return os.path.dirname(sys.executable)
    # Si es Python normal (.py), la base es donde está este script
    return os.path.dirname(os.path.abspath(__file__))

LLAVES_GEMINI = []

# Limpiamos la lista por si dejas un texto vacío o borras todas
LLAVES_GEMINI = [k for k in LLAVES_GEMINI if k.strip()]

# --- CONFIGURACIÓN ---
ANCHO, ALTO = 1100, 750
CELDAS = 15
BALDOSA_W, BALDOSA_H = 64, 32
OFFSET_X = ANCHO // 2
OFFSET_Y = 150 
FPS = 60

# --- COLORES (¡Ahora sí están todos!) ---
NEGRO = (15, 15, 20)
BLANCO = (255, 255, 255)
GRIS_TABLERO = (40, 40, 45)
COLOR_OBSTACULO = (80, 80, 90)
AZUL_JUGADOR = (50, 150, 255)
ROJO_ENEMIGO = (220, 50, 50)
AMARILLO = (255, 215, 0)
VERDE_HOVER = (100, 255, 100, 120) # Con transparencia
# --- COLORES DE HOVER (RGBA) ---
VERDE_RANGO = (100, 255, 100, 150) # Verde traslúcido
ROJO_RANGO = (255, 100, 100, 150)  # Rojo traslúcido
MORADO_AOE = (150, 100, 255, 150) # Un color místico para las habilidades en área

# --- MATEMÁTICA ISOMÉTRICA ---
def proyectar(x, y):
    """Convierte coordenadas de grilla en píxeles (centro de la baldosa)"""
    px = (x - y) * (BALDOSA_W // 2) + OFFSET_X
    py = (x + y) * (BALDOSA_H // 2) + OFFSET_Y
    return px, py

def proyectar_inversa(mx, my):
    """Convierte píxeles del mouse en coordenadas de grilla (x, y)"""
    temp_x = mx - OFFSET_X
    temp_y = my - OFFSET_Y
    gx = (temp_y / (BALDOSA_H / 2) + temp_x / (BALDOSA_W / 2)) / 2
    gy = (temp_y / (BALDOSA_H / 2) - temp_x / (BALDOSA_W / 2)) / 2
    return int(round(gx)), int(round(gy))

def a_estrella(inicio, destino, obstaculos):
    lista_abierta = []
    heapq.heappush(lista_abierta, (0, inicio))
    procedencia = {inicio: None}
    costo_hasta_ahora = {inicio: 0}
    while lista_abierta:
        actual = heapq.heappop(lista_abierta)[1]
        if actual == destino: break
        for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            vecino = (actual[0] + dx, actual[1] + dy)
            if 0 <= vecino[0] < CELDAS and 0 <= vecino[1] < CELDAS and vecino not in obstaculos:
                nuevo_costo = costo_hasta_ahora[actual] + 1
                if vecino not in costo_hasta_ahora or nuevo_costo < costo_hasta_ahora[vecino]:
                    costo_hasta_ahora[vecino] = nuevo_costo
                    prioridad = nuevo_costo + abs(destino[0] - vecino[0]) + abs(destino[1] - vecino[1])
                    heapq.heappush(lista_abierta, (prioridad, vecino))
                    procedencia[vecino] = actual
    if destino not in procedencia: return []
    camino = []
    curr = destino
    while curr != inicio:
        camino.append(curr); curr = procedencia[curr]
    camino.reverse()
    return camino

# --- AÑADIR FUERA DE LA CLASE ---
"""
CLASES_UNIDADES = {
    "Héroe": {
        "hp": 120, "mana": 40, "atk": 35, "mag": 10, "mov": 4, "rng": 1, "vel": 110,
        "crecimiento": {"hp": 10, "mana": 0, "atk": 10, "mag": 2, "vel": 0},
        "skills": [
            {"nombre": "Corte Veloz", "costo": 1, "costo_mana": 15, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 1.5},
            {"nombre": "Tajo Sagrado", "costo": 1, "costo_mana": 30, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 2}
        ]
    },
    "Cazadora": {
        "hp": 85, "mana": 50, "atk": 25, "mag": 10, "mov": 3, "rng": 4, "vel": 125,
        "crecimiento": {"hp": 5, "mana": 5, "atk": 10, "mag": 2, "vel": 0},
        "skills": [
            {"nombre": "Flecha Fuego", "costo": 1, "costo_mana": 15, "tipo": "ataque", "rng": 5, "usa_magia": False, "escalado": 1.5},
            {"nombre": "Lluvia Flechas", "costo": 1, "costo_mana": 35, "tipo": "aoe", "rng": 4,"rng_aoe": 1, "usa_magia": False, "escalado": 1.5}
        ]
    },
    "Mago": {
        "hp": 75, "mana": 70, "atk": 20, "mag": 35, "mov": 3, "rng": 3, "vel": 105,
        "escala_visual": 1.2,
        "crecimiento": {"hp": 10, "mana": 5, "atk": 5, "mag": 5, "vel": 0},
        "skills": [
            {"nombre": "Bola Fuego", "costo": 1, "costo_mana": 35, "tipo": "ataque", "rng": 4, "usa_magia": True, "escalado": 1.5},
            {"nombre": "Debilitar", "costo": 1, "costo_mana": 20, "tipo": "debuff", "subtipo": "bajar_atk", "duracion": 3, "escalado": 0.5, "rng": 3, "usa_magia": True}
        ]
    },
    "Soporte": {
        "hp": 90, "mana": 90, "atk": 15, "mag": 30, "mov": 3, "rng": 3, "vel": 115,
        "crecimiento": {"hp": 10, "mana": 10, "atk": 5, "mag": 10, "vel": 0},
        "skills": [
            {"nombre": "Curar Light", "costo": 1, "costo_mana": 25, "tipo": "cura", "rng": 3, "usa_magia": True, "escalado": 1.5},
            {"nombre": "Escudo Aura", "costo": 1, "costo_mana": 30, "tipo": "buff", "subtipo": "escudo", "duracion": 99, "rng": 3, "usa_magia": True}
        ]
    },
    "Tanque": {
        "hp": 200, "mana": 30, "atk": 20, "mag": 10, "mov": 2, "rng": 1, "vel": 100,
        "crecimiento": {"hp": 15, "mana": 5, "atk": 5, "mag": 2, "vel": 0},
        "skills": [
            {"nombre": "Provocar", "costo": 1, "costo_mana": 10, "tipo": "provocar", "rng": 4, "duracion": 1, "usa_magia": False, "auto_casteo": True},
            {"nombre": "Escudazo", "costo": 1, "costo_mana": 15, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 1.5}
        ]
    },
    # Enemigos básicos (puedes darles maná 0 si solo usan ataques básicos)
    # Enemigos con Habilidades Reales
    "Peon": {
        "hp": 60, "mana": 20, "atk": 15, "mag": 10, "mov": 3, "rng": 1, "vel": 90,
        "skills": [
            {"nombre": "Ataque Feroz", "costo": 1, "costo_mana": 15, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 2}
        ]
    },
    "Ogro": {
        "hp": 180, "mana": 30, "atk": 30, "mag": 10, "mov": 2, "rng": 1, "vel": 75,
        "skills": [
            {"nombre": "Ataque Feroz", "costo": 2, "costo_mana": 15, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 2},
            {"nombre": "Terremoto", "costo": 1, "costo_mana": 25, "tipo": "aoe", "rng": 1, "usa_magia": False, "escalado": 1.5} # Pega en área a su alrededor
        ]
    },
    "Elite": {
        "hp": 350, "mana": 50, "atk": 55, "mag": 40, "mov": 3, "rng": 2, "vel": 100,
        "skills": [
            {"nombre": "Cura Vil", "costo": 1, "costo_mana": 30, "tipo": "cura", "rng": 3, "usa_magia": True, "escalado": 1.5} # Puede curar a otros enemigos
        ]
    }
}
"""
CLASES_UNIDADES = {
    # ==========================================
    # >>> CLASES ALIADAS (4 Habilidades c/u) <<<
    # ==========================================
    "Héroe": {
        "hp": 120, "mana": 40, "atk": 35, "mag": 10, "mov": 4, "rng": 1, "vel": 110,
        "escala_visual": 1.25,
        "animacion_base": "embestida", # <<< Ataque normal: Corre y golpea
        "crecimiento": {"hp": 10, "mana": 5, "atk": 4, "mag": 2, "vel": 0},
        "skills": [
            {"nombre": "Corte Veloz", "costo": 1, "costo_mana": 15, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 1.5, "animacion": "embestida","sfx_impacto": "sfx_ataque"},
            {"nombre": "Tajo Letal", "costo": 1, "costo_mana": 30, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 2.2, "animacion": "embestida","sfx_impacto": "sfx_ataque"},
            {"nombre": "Grito de Guerra", "costo": 1, "costo_mana": 20, "tipo": "buff", "subtipo": "subir_atk", "duracion": 3, "escalado": 1.5, "usa_magia": True, "auto_casteo": True, "animacion": "brinco","sfx_impacto": "sfx_buffo"},
            {"nombre": "Onda de impacto", "costo": 1, "costo_mana": 35, "tipo": "aoe", "rng": 1, "rng_aoe": 2, "usa_magia": False, "escalado": 1.2, "auto_casteo": True, "animacion": "brinco" ,"sfx_impacto": "sfx_ataque"}
        ]
    },
    "Soporte": { # Sustituto de la Cazadora (Full Control)
        "hp": 100, "mana": 60, "atk": 15, "mag": 30, "mov": 4, "rng": 4, "vel": 100,
        "escala_visual": 1.2,
        "animacion_base": "brinco", # <<< Ataque normal: Dispara magia desde su sitio
        "crecimiento": {"hp": 5, "mana": 5, "atk": 2, "mag": 3, "vel": 0},
        "skills": [
            {"nombre": "Orbe Arcano", "costo": 1, "costo_mana": 15, "tipo": "ataque", "rng": 4, "usa_magia": True, "escalado": 1.2, "animacion": "brinco","sfx_impacto": "sfx_magia"},
            {"nombre": "Fortalecimiento", "costo": 1, "costo_mana": 25, "tipo": "buff", "subtipo": "subir_atk", "duracion": 3, "escalado": 0.4, "rng": 4, "usa_magia": True, "animacion": "brinco","sfx_impacto": "sfx_buffo"},
            {"nombre": "Concentración", "costo": 1, "costo_mana": 25, "tipo": "buff", "subtipo": "subir_mag", "duracion": 3, "escalado": 0.3, "rng": 4, "usa_magia": True, "animacion": "brinco","sfx_impacto": "sfx_buffo"},
            {"nombre": "Extenuar", "costo": 1, "costo_mana": 30, "tipo": "debuff", "subtipo": "bajar_atk", "duracion": 2, "escalado": 0.25, "rng": 4, "usa_magia": True, "animacion": "brinco","sfx_impacto": "sfx_debuffo"}
        ]
    },
    "Hechicera": {
        "hp": 105, "mana": 70, "atk": 20, "mag": 35, "mov": 4, "rng": 4, "vel": 105,
        "escala_visual": 1.2,
        "animacion_base": "brinco",
        "crecimiento": {"hp": 10, "mana": 5, "atk": 2, "mag": 5, "vel": 0},
        "skills": [
            {"nombre": "Bola Fuego", "costo": 1, "costo_mana": 25, "tipo": "ataque", "rng": 4, "usa_magia": True, "escalado": 1.5, "animacion": "brinco","sfx_impacto": "sfx_magia"},
            {"nombre": "Debilitar", "costo": 1, "costo_mana": 20, "tipo": "debuff", "subtipo": "bajar_atk", "duracion": 3, "escalado": 0.15, "rng": 4, "usa_magia": True, "animacion": "brinco","sfx_impacto": "sfx_debuffo"},
            {"nombre": "Nova Escarcha", "costo": 2, "costo_mana": 60, "tipo": "aoe", "rng": 4, "rng_aoe": 2, "usa_magia": True, "escalado": 2.0, "animacion": "brinco","sfx_impacto": "sfx_magia"},
            {"nombre": "Enfoque Arcano", "costo": 1, "costo_mana": 25, "tipo": "buff", "subtipo": "subir_mag", "duracion": 3, "valor": 20, "auto_casteo": True, "animacion": "brinco","sfx_impacto": "sfx_buffo"}
        ]
    },
    "Sanadora": {
        "hp": 100, "mana": 90, "atk": 15, "mag": 30, "mov": 4, "rng": 4, "vel": 105,
        "animacion_base": "brinco",
        "crecimiento": {"hp": 10, "mana": 5, "atk": 2, "mag": 8, "vel": 0},
        "skills": [
            {"nombre": "Curar Menor", "costo": 1, "costo_mana": 25, "tipo": "cura", "rng": 3, "usa_magia": True, "escalado": 1.5, "animacion": "brinco","sfx_impacto": "sfx_buffo"},
            {"nombre": "Escudo Protector", "costo": 1, "costo_mana": 50, "tipo": "buff", "subtipo": "escudo", "duracion": 99, "rng": 3, "usa_magia": True, "animacion": "brinco","sfx_impacto": "sfx_buffo"},
            {"nombre": "Cura Mayor", "costo": 1, "costo_mana": 60, "tipo": "cura", "rng": 3, "rng_aoe": 2, "usa_magia": True, "escalado": 3.0, "animacion": "brinco","sfx_impacto": "sfx_buffo"},
            {"nombre": "Revitalizar", "costo": 1, "costo_mana": 30, "tipo": "cura_mana", "escalado": 1.5, "rng": 3, "usa_magia": True, "animacion": "brinco","sfx_impacto": "sfx_buffo"}
        ]
    },
    "Tanque": {
        "hp": 200, "mana": 30, "atk": 20, "mag": 10, "mov": 3, "rng": 1, "vel": 100,
        "escala_visual": 1.3,
        "animacion_base": "embestida",
        "crecimiento": {"hp": 15, "mana": 5, "atk": 4, "mag": 2, "vel": 0},
        "skills": [
            {"nombre": "Provocar", "costo": 1, "costo_mana": 30, "tipo": "provocar", "rng_aoe": 3, "duracion": 1, "usa_magia": False, "auto_casteo": True, "animacion": "brinco","sfx_impacto": "sfx_debuffo"},
            {"nombre": "Escudazo", "costo": 1, "costo_mana": 10, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 1.5, "animacion": "embestida","sfx_impacto": "sfx_ataque"},
            {"nombre": "Piel Hierro", "costo": 1, "costo_mana": 20, "tipo": "buff", "subtipo": "defensa_up", "valor": 0.25, "duracion": 2, "auto_casteo": True, "usa_magia": False, "animacion": "brinco","sfx_impacto": "sfx_buffo"},
            {"nombre": "Temblor", "costo": 1, "costo_mana": 15, "tipo": "aoe", "rng": 2, "rng_aoe": 1, "usa_magia": False, "escalado": 1.0, "animacion": "brinco","sfx_impacto": "sfx_magia"} # Salta en su sitio para golpear el suelo
        ]
    },

    # ==========================================
    # >>> ENEMIGOS (Peón 1, Resto 2)         <<<
    # ==========================================
    "Lacayo": {
        "hp": 60, "mana": 20, "atk": 15, "mag": 10, "mov": 4, "rng": 1, "vel": 90,
        "animacion_base": "embestida",
        "skills": [
            {"nombre": "Ataque Feroz", "costo": 1, "costo_mana": 15, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 2, "animacion": "embestida","sfx_impacto": "sfx_ataque"}
        ]
    },
    "Troll": {
        "hp": 150, "mana": 30, "atk": 30, "mag": 10, "mov": 4, "rng": 1, "vel": 75,
        "escala_visual": 1.3,
        "animacion_base": "embestida",
        "skills": [
            {"nombre": "Golpe Brutal", "costo": 1, "costo_mana": 15, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 2, "animacion": "embestida","sfx_impacto": "sfx_ataque"},
            {"nombre": "Terremoto", "costo": 2, "costo_mana": 25, "tipo": "aoe", "rng": 2, "rng_aoe": 1, "usa_magia": False, "escalado": 1.5, "animacion": "brinco","sfx_impacto": "sfx_ataque"}
        ]
    },
    "Ogro": {
        "hp": 300, "mana": 50, "atk": 55, "mag": 40, "mov": 4, "rng": 1, "vel": 100,
        "escala_visual": 1.4,
        "animacion_base": "embestida",
        "skills": [
            {"nombre": "Cura Vil", "costo": 1, "costo_mana": 30, "tipo": "cura", "rng": 4, "usa_magia": True, "escalado": 1.5, "animacion": "brinco","sfx_impacto": "sfx_buffo"},
            {"nombre": "Tajo Ejecutor", "costo": 1, "costo_mana": 25, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 2.5, "animacion": "embestida","sfx_impacto": "sfx_ataque"}
        ]
    },
    "Cultista": {
        "hp": 110, "mana": 30, "atk": 10, "mag": 35, "mov": 4, "rng": 4, "vel": 95,
        "animacion_base": "brinco",
        "skills": [
            {"nombre": "Orbe Oscuro", "costo": 1, "costo_mana": 20, "tipo": "ataque", "rng": 4, "usa_magia": True, "escalado": 1.8, "animacion": "brinco","sfx_impacto": "sfx_magia"},
            {"nombre": "Furia de Sangre", "costo": 1, "costo_mana": 10, "tipo": "buff", "subtipo": "subir_atk", "duracion": 3, "escalado": 0.5, "rng": 4, "usa_magia": True, "animacion": "brinco","sfx_impacto": "sfx_buffo"}
        ]
    },
    "Acechador": {
        "hp": 70, "mana": 20, "atk": 45, "mag": 10, "mov": 4, "rng": 1, "vel": 130,
        "animacion_base": "embestida",
        "skills": [
            {"nombre": "Puñalada", "costo": 1, "costo_mana": 15, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 2.8, "animacion": "embestida","sfx_impacto": "sfx_ataque"},
            {"nombre": "Polvo Cegador", "costo": 1, "costo_mana": 10, "tipo": "debuff", "subtipo": "bajar_atk", "duracion": 2, "escalado": 0.4, "rng": 2, "usa_magia": False, "animacion": "brinco","sfx_impacto": "sfx_debuffo"} # Brinco queda perfecto como un lanzamiento rápido de humo/polvo en su sitio
        ]
    }
}
# --- CLASES ---
class Unidad:
    def __init__(self, x, y, equipo, stats, plantilla, nombre):
        self.x, self.y = x, y
        self.nombre, self.equipo = nombre, equipo
        self.plantilla = plantilla
        self.skills = plantilla.get("skills", [])
        self.buffs = []
        self.hp_max = plantilla["hp"] 
        self.max_hp = self.hp_max
        # Stats Base
        self.max_hp = stats.get('hp', 100)
        self.hp = self.max_hp
        self.atk = stats.get('atk', 20)
        self.mag = stats.get('mag', 10) # >>> NUEVA ESTADÍSTICA <<<
        self.mov = stats.get('mov', 3)
        self.rng = stats.get('rng', 1)
        self.vel = stats.get('vel', 100)
        self.escala_visual = plantilla.get("escala_visual", 1.0)
        # Stats Modificables (Para los objetos/habilidades futuros)
        self.rng_base = stats.get('rng', 1)
        self.rng_bonus = 0 # Las habilidades/objetos sumarán aquí
        
        self.ap = 2
        self.buffs = [] # Lista de diccionarios: {'nombre': 'Ataque+', 'turnos': 2, 'img': color}
        self.ap_max = 2 # Por si un objeto te da +1 AP permanente
        
        self.av_actual = 10000 / self.vel
        self.px, self.py = proyectar(x, y)
        self.camino_anim = []
        self.moviendose = False
        self.mana_max = plantilla.get("mana", 50)
        self.mana = self.mana_max
        # >>> VARIABLES PURAMENTE VISUALES (Fire and Forget) <<<
        self.anim_visual_activa = False
        self.anim_visual_frame = 0
        self.anim_offset_x = 0
        self.anim_offset_y = 0
        self.anim_tipo = "brinco"
        self.anim_dx = 0
        self.anim_dy = 0
        
        # Leemos del diccionario qué tipo de ataque básico tiene por defecto
        self.animacion_base = plantilla.get("animacion_base", "embestida")
        # >>> NUEVO: ¿Hacia dónde mira al nacer? <<<
        self.direccion = "no" if equipo == 'enemigo' else "so" # Puede ser 'se', 'so', 'ne', 'no'

    @property
    def rango_total(self):
        """Calcula el rango actual sumando bonos."""
        return self.rng_base + self.rng_bonus
    
    @property
    def atk_total(self):
        bonos = sum(b.get('valor', 0) for b in self.buffs if b.get('subtipo') == 'subir_atk')
        penalizaciones = sum(b.get('valor', 0) for b in self.buffs if b.get('subtipo') == 'bajar_atk')
        return max(0, self.atk + bonos - penalizaciones)
    
    @property
    def mag_total(self):
        bonos = sum(b.get('valor', 0) for b in self.buffs if b.get('subtipo') == 'subir_mag')
        penalizaciones = sum(b.get('valor', 0) for b in self.buffs if b.get('subtipo') == 'bajar_mag')
        return max(0, self.mag + bonos - penalizaciones)
    
    @property
    def vel_total(self):
        bonos = sum(b.get('valor', 0) for b in self.buffs if b.get('subtipo') == 'subir_vel')
        penalizaciones = sum(b.get('valor', 0) for b in self.buffs if b.get('subtipo') == 'bajar_vel')
        return max(1, self.vel + bonos - penalizaciones) # Nunca bajará de 1 para evitar bugs matemáticos

    @property
    def mov_total(self):
        bonos = sum(b.get('valor', 0) for b in self.buffs if b.get('subtipo') == 'subir_mov')
        penalizaciones = sum(b.get('valor', 0) for b in self.buffs if b.get('subtipo') == 'bajar_mov')
        return max(0, self.mov + bonos - penalizaciones)

    def esta_en_rango(self, objetivo):
        dist_x = abs(self.x - objetivo.x)
        dist_y = abs(self.y - objetivo.y)
        return max(dist_x, dist_y) <= self.rango_total

    def recibir_danio(self, cantidad):
        escudo = next((b for b in self.buffs if b.get('subtipo') == 'escudo'), None)
        if escudo:
            self.buffs.remove(escudo) # El escudo se rompe
            return False, True, 0 # >>> Retorna 0 daño
            
        defensa = next((b for b in self.buffs if b.get('subtipo') == 'defensa_up'), None)
        if defensa:
            # Restamos el porcentaje. Si el valor es 0.25, el multiplicador será 0.75
            porcentaje_bloqueado = defensa.get('valor', 0.3)
            multiplicador_danio = 1.0 - porcentaje_bloqueado
            
            cantidad = max(1, int(cantidad * multiplicador_danio))
            
        self.hp = max(0, self.hp - cantidad)
        if self.nombre == "Tanque" and self.hp > 0:
            ganancia = int(cantidad * 0.10)
            self.mana = min(self.mana_max, self.mana + max(5, ganancia))
            print(f"¡El Tanque bloqueó el golpe y generó {ganancia} de Maná!")
            
        return self.hp <= 0, False, cantidad # >>> Devolvemos la cantidad real aplicada
    
    # ... (mantén tus métodos de actualizar() y dibujar() como estaban)

    def actualizar(self, motor_juego=None):
        # =========================================================
        # 1. CONGELAMIENTO POR ANIMACIÓN (El cuarto de segundo)
        # =========================================================
        # Si el temporizador de giro es mayor a 0, le restamos 1 y abortamos el movimiento.
        # El personaje se queda quieto "posando" para la cámara.
        if getattr(self, 'retraso_giro', 0) > 0:
            self.retraso_giro -= 1
            return 

        # =========================================================
        # 2. LÓGICA DE MOVIMIENTO Y GIRO
        # =========================================================
        if self.camino_anim:
            t_x, t_y = self.camino_anim[0]
            
            # Guardamos la cara actual antes de calcular la nueva
            direccion_anterior = self.direccion
            
            # Calculamos hacia dónde debería mirar idealmente para dar este paso
            self.mirar_hacia(t_x, t_y)
            direccion_nueva = self.direccion
            
            # Filtro de giros bruscos de 90 Grados
            pares_giros = {
                ("se", "so"): "s", ("so", "se"): "s",
                ("no", "ne"): "n", ("ne", "no"): "n",
                ("se", "ne"): "e", ("ne", "se"): "e",
                ("so", "no"): "o", ("no", "so"): "o"
            }
            
            # Si el giro coincide con un salto brusco en el diccionario, lo interceptamos
            if (direccion_anterior, direccion_nueva) in pares_giros:
                self.direccion = pares_giros[(direccion_anterior, direccion_nueva)] # Ponemos la cara intermedia (Ej: 's')
                self.retraso_giro = 5 # Cargamos el temporizador con 15 frames (0.25 segundos)
                return # Cortamos la función AQUÍ MISMO para que sus píxeles no avancen

            # =========================================================
            # 3. AVANCE FÍSICO DE LOS PÍXELES (Solo ocurre si no está congelado)
            # =========================================================
            t_px, t_py = proyectar(t_x, t_y)
            dx, dy = t_px - self.px, t_py - self.py
            dist = math.hypot(dx, dy)
            
            if dist > 10:
                self.px += (dx/dist)*10; self.py += (dy/dist)*10
            else:
                self.px, self.py = t_px, t_py
                self.x, self.y = self.camino_anim.pop(0)
                if not self.camino_anim: self.moviendose = False

        # =========================================================
        # >>> ANIMACIÓN COSMÉTICA INDEPENDIENTE <<<
        # =========================================================
        if getattr(self, 'anim_visual_activa', False):
            self.anim_visual_frame += 1
            duracion = 10 
            
            # =======================================================
            # 1. FOTOGRAMA 1: DESPEGUE (Suena el brinco y salen los efectos)
            # =======================================================
            if self.anim_visual_frame == 1 and motor_juego:
                # 1. Reproducir el sonido inicial (el salto o carga mágica)
                if getattr(self, 'anim_sfx_inicio', None):
                    motor_juego.reproducir_sfx(self.anim_sfx_inicio)
                    
                # =======================================================
                # >>> 2. CONDICIONAL DE EFECTOS VISUALES (El DISPARADOR)
                # =======================================================
                if getattr(self, 'anim_paquete', None) and self.anim_paquete.get('skill'):
                    skill = self.anim_paquete['skill']
                    obj = self.anim_paquete['objetivo']
                    
                    # Extraemos la coordenada exacta (Soporta AoE y Unitarget)
                    tx, ty = obj if isinstance(obj, tuple) else (obj.x, obj.y)
                    
                    # AQUÍ DEFINES QUÉ HACE CADA HABILIDAD
                    if skill["nombre"] == "Bola Fuego":
                        # Sale en el frame 1 e impacta en el 20 (viaja exactamente 19 frames)
                        motor_juego.lanzar_proyectil(
                            origen_iso=(self.x, self.y),
                            destino_iso=(tx, ty),
                            asset_proy="bola_fuego",
                            duracion_frames=9 # <<< Aquí pasamos los fotogramas exactos
                        )
                        
                    elif skill["nombre"] == "Orbe Oscuro":
                        # Sale en el frame 1 e impacta en el 20 (viaja exactamente 19 frames)
                        motor_juego.lanzar_proyectil(
                            origen_iso=(self.x, self.y),
                            destino_iso=(tx, ty),
                            asset_proy="orbe_oscuro",
                            duracion_frames=9 # <<< Aquí pasamos los fotogramas exactos
                        )

                    elif skill["nombre"] == "Orbe Arcano":
                        # Sale en el frame 1 e impacta en el 20 (viaja exactamente 19 frames)
                        motor_juego.lanzar_proyectil(
                            origen_iso=(self.x, self.y),
                            destino_iso=(tx, ty),
                            asset_proy="orbe_mana",
                            duracion_frames=9 # <<< Aquí pasamos los fotogramas exactos
                        )

                    elif skill["nombre"] == "Nova Escarcha":
                        # Hace estallar una animación estática instantáneamente en el lugar
                        motor_juego.crear_animacion_estatica(
                            coord_iso=(tx, ty),
                            frames_anim=["exp_1", "exp_2", "exp_3", "exp_4","exp_5", "exp_6", "exp_7", "exp_8"], tamano=BALDOSA_W * 4, # Tus frames de hielo/explosión
                            velocidad=0.25
                        )

                
            # =======================================================
            # 2. FOTOGRAMA 12: IMPACTO FÍSICO (Abre caja y suena golpe)
            # =======================================================
            if self.anim_tipo == "embestida" and self.anim_visual_frame == 6:
                if getattr(self, 'anim_sfx_impacto', None) and motor_juego:
                    motor_juego.reproducir_sfx(self.anim_sfx_impacto)
                if getattr(self, 'anim_paquete', None) and motor_juego:
                    motor_juego.resolver_accion_pendiente(self.anim_paquete)
                    self.anim_paquete = None # Vaciamos para no repetir

            # =======================================================
            # 3. FOTOGRAMA 20: ATERRIZAJE MÁGICO (Abre caja y suena buffo)
            # =======================================================
            if self.anim_tipo == "brinco" and self.anim_visual_frame == 10:
                if getattr(self, 'anim_sfx_impacto', None) and motor_juego:
                    motor_juego.reproducir_sfx(self.anim_sfx_impacto)
                if getattr(self, 'anim_paquete', None) and motor_juego:
                    motor_juego.resolver_accion_pendiente(self.anim_paquete)
                    self.anim_paquete = None

            # ---> AQUÍ DEBAJO SIGUE TU CÓDIGO NORMAL DEL SENO Y FASES (if self.anim_visual_frame <= duracion:) <---

            if self.anim_visual_frame <= duracion:
                progreso = self.anim_visual_frame / float(duracion)
                curva = math.sin(math.pi * progreso) # Sube a 1 y baja a 0 suavemente
                
                if self.anim_tipo == "brinco":
                    # Se eleva 30 píxeles hacia arriba (Y negativa)
                    self.anim_offset_y = -curva * 30
                    self.anim_offset_x = 0
                    
                elif self.anim_tipo == "embestida":
                    # FASE 1: Anticipación (Fotogramas 1 al 8)
                    # La ficha retrocede un poco y se eleva tomando vuelo
                    if self.anim_visual_frame <= 8:
                        progreso = self.anim_visual_frame / 8.0
                        # Retrocede 10 píxeles y se eleva 20
                        self.anim_offset_x = -self.anim_dx * (10 * progreso)
                        self.anim_offset_y = -self.anim_dy * (10 * progreso) - (20 * progreso)
                        
                    # FASE 2: El Impacto (Fotogramas 9 al 12)
                    # Avanza rapidísimo hacia el objetivo bajando de golpe (da la sensación de peso)
                    elif self.anim_visual_frame <= 12:
                        progreso = (self.anim_visual_frame - 8) / 4.0
                        
                        # Transición de la posición de retroceso (-10) al golpe final (+25)
                        arrastre_x = -self.anim_dx * 10 * (1 - progreso) + self.anim_dx * 25 * progreso
                        arrastre_y = -self.anim_dy * 10 * (1 - progreso) + self.anim_dy * 25 * progreso
                        
                        # Cae en picada perdiendo los 20 píxeles de altura
                        elevacion = -20 * (1 - progreso)
                        
                        self.anim_offset_x = arrastre_x
                        self.anim_offset_y = arrastre_y + elevacion
                        
                    # FASE 3: La Recuperación (Fotogramas 13 al 20)
                    # Se desliza suavemente de vuelta a su casilla original
                    else:
                        progreso = (self.anim_visual_frame - 12) / 8.0
                        self.anim_offset_x = self.anim_dx * 25 * (1 - progreso)
                        self.anim_offset_y = self.anim_dy * 25 * (1 - progreso)
            else:
                self.anim_visual_activa = False
                self.anim_offset_x = 0
                self.anim_offset_y = 0

    def mirar_hacia(self, tx, ty):
        """Hace que el personaje gire en 8 direcciones usando trigonometría isométrica."""
        dx = tx - self.x
        dy = ty - self.y
        
        # Si se tira una magia a sí mismo, no gira
        if dx == 0 and dy == 0: return 
        
        # 1. Convertimos la grilla a perspectiva isométrica visual
        visual_dx = dx - dy
        visual_dy = dx + dy
        
        # 2. Obtenemos el ángulo en radianes y lo pasamos a grados (-180 a 180)
        angulo = math.degrees(math.atan2(visual_dy, visual_dx))
        
        # 3. Normalizamos a un círculo perfecto de 360 grados positivos
        if angulo < 0: angulo += 360
        
        # 4. Repartimos en 8 rebanadas de 45 grados exactos
        if 22.5 <= angulo < 67.5: self.direccion = "se"
        elif 67.5 <= angulo < 112.5: self.direccion = "s"
        elif 112.5 <= angulo < 157.5: self.direccion = "so"
        elif 157.5 <= angulo < 202.5: self.direccion = "o"
        elif 202.5 <= angulo < 247.5: self.direccion = "no"
        elif 247.5 <= angulo < 292.5: self.direccion = "n"
        elif 292.5 <= angulo < 337.5: self.direccion = "ne"
        else: self.direccion = "e" # Entre 337.5 y 22.5

    def activar_animacion_visual(self, tipo, tx, ty, sfx_inicio=None, sfx_impacto=None, paquete=None):
        """Dispara un efecto cosmético y transporta una caja de lógica diferida."""
        self.anim_visual_activa = True
        self.anim_visual_frame = 0
        self.anim_tipo = tipo
        
        # >>> NUEVO: Guardamos los dos sonidos y la caja <<<
        self.anim_sfx_inicio = sfx_inicio
        self.anim_sfx_impacto = sfx_impacto
        self.anim_paquete = paquete
        # Calculamos la dirección del empuje visual en píxeles
        dx = proyectar(tx, ty)[0] - self.px
        dy = proyectar(tx, ty)[1] - self.py
        dist = math.hypot(dx, dy) if math.hypot(dx, dy) > 0 else 1
        
        self.anim_dx = dx / dist
        self.anim_dy = dy / dist

    def dibujar(self, pantalla, motor_juego):
        # 1. Armamos el nombre del archivo. Ej: "heroe_se"
        nombre_limpio = self.nombre.split(" Lv.")[0].lower() 
        clave_imagen = f"{nombre_limpio}_{self.direccion}" 
        
        # 2. Le pedimos la imagen al motor_juego (usando un tamaño dinámico basado en tu baldosa)
        # Usamos el 90% del ancho de la baldosa para que no se salga de los bordes
        ancho_base = int(BALDOSA_W * 0.9)
        ancho_deseado = int(ancho_base * self.escala_visual)
        img_personaje = motor_juego.obtener_asset(clave_imagen, ancho_deseado)
        
        if img_personaje:
            img_w, img_h = img_personaje.get_size()
            
            # >>> AJUSTE DE ESTIRAMIENTO VERTICAL COMPENSATORIO <<<
            # Si la unidad mira al Sur, Norte, Este u Oeste, multiplicamos su altura (ej. un 35% más).
            # Puedes calibrar el valor 1.35 al factor que mejor funcione con tu diseño.
            if self.direccion in ["s", "n", "e", "o"]:
                img_h = int(img_h * 1.0)
                img_personaje = pygame.transform.scale(img_personaje, (img_w, img_h))
            
            # 3. Lo centramos y lo subimos un poco para que pise el pasto
            offset_x = self.px - (img_w // 2) + getattr(self, 'anim_offset_x', 0)
            offset_y = self.py - img_h + int(15 * (ALTO / 750.0)) + getattr(self, 'anim_offset_y', 0)
            
            pantalla.blit(img_personaje, (offset_x, offset_y))
            
        else:
            # CÓDIGO DE RESPALDO (El Prisma): Por si se te olvida poner el PNG de algún personaje
            color = AZUL_JUGADOR if self.equipo == 'aliado' else ROJO_ENEMIGO
            base = [(self.px, self.py + 8), (self.px + 18, self.py), (self.px, self.py - 8), (self.px - 18, self.py)]
            top = [(p[0], p[1] - 45) for p in base]
            pygame.draw.polygon(pantalla, [c*0.6 for c in color], [base[0], top[0], top[1], base[1]]) 
            pygame.draw.polygon(pantalla, [c*0.8 for c in color], [base[0], top[0], top[3], base[3]]) 
            pygame.draw.polygon(pantalla, color, top)

class TextoFlotante:
    def __init__(self, texto, px, py, color=(255, 50, 50)):
        self.texto = str(texto)
        self.px = px  # Posición X en píxeles de la pantalla
        self.py = py  # Posición Y en píxeles de la pantalla
        self.color = color
        self.vida = 45  # Duración en frames (a 60fps, durará 0.75 segundos)
        self.velocidad_y = -1.2  # Qué tan rápido sube (negativo sube en Pygame)
        self.alpha = 255  # Opacidad inicial (totalmente visible)
        # --- RUTAS DE TIPOGRAFÍAS ---
        # --- RUTAS DE TIPOGRAFÍAS ---
        self.ruta_fuente_reg = os.path.join(obtener_ruta_base(), "assets", "mclow.ttf")
        self.ruta_fuente_bold = os.path.join(obtener_ruta_base(), "assets", "mclow.ttf")
        #self.ruta_fuente_bold.set_bold(True)
    def actualizar(self):
        """Mueve el texto hacia arriba y calcula el desvanecimiento."""
        self.py += self.velocidad_y
        self.vida -= 1
        
        # En los últimos 20 frames de vida, empieza a desaparecer suavemente
        if self.vida < 20:
            self.alpha = max(0, int((self.vida / 20) * 255))

    def dibujar(self, pantalla, factor):
        """Dibuja el texto con transparencia en la pantalla."""
        if self.alpha <= 0: return

        # Fuente pequeña para evitar la porquería visual
        tam_letra = max(11, int(30 * factor))
        fuente_daño = pygame.font.Font(self.ruta_fuente_reg, tam_letra)
        
        # Renderizar texto base
        surf_texto = fuente_daño.render(self.texto, True, self.color)
        
        # Truco mágico para aplicar la transparencia (Alpha) en Pygame
        surf_con_alpha = pygame.Surface(surf_texto.get_size(), pygame.SRCALPHA)
        surf_con_alpha.fill((255, 255, 255, self.alpha))
        surf_con_alpha.blit(surf_texto, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        
        # Centrar el texto un poco sobre la posición de la unidad
        pantalla.blit(surf_con_alpha, (self.px - surf_texto.get_width() // 2, self.py))

class TicTocoTactics:
    def __init__(self):
        # --- NUEVO: INICIALIZADOR DE LLAVES ---
        self.indice_llave_actual = 0
        self.llaves_disponibles = len(LLAVES_GEMINI) > 0
        
        if self.llaves_disponibles:
            # Si hay llaves, cargamos la primera en el sistema
            os.environ["GOOGLE_API_KEY"] = LLAVES_GEMINI[0]
            self.usar_llm = False
        else:
            self.usar_llm = False
        pygame.init()
        pygame.mixer.init() # >>> NUEVO: Encender el motor de audio
        self.pantalla = pygame.display.set_mode((ANCHO, ALTO))
        pygame.display.set_caption("The Corrupted Forest")
        self.reloj = pygame.time.Clock()
        # =========================================================
        # >>> PANTALLA DE CARGA RÁPIDA <<<
        # =========================================================
        # Pintamos el fondo oscuro
        self.pantalla.fill(NEGRO) 
        
        # Creamos una fuente temporal solo para este mensaje
        fuente_temp = pygame.font.SysFont("arial", 40, bold=True)
        txt_carga = fuente_temp.render("Cargando...", True, AMARILLO)
        
        # Lo centramos en la pantalla
        cx = ANCHO // 2 - txt_carga.get_width() // 2
        cy = ALTO // 2 - txt_carga.get_height() // 2
        self.pantalla.blit(txt_carga, (cx, cy))
        
        # ¡ESTA LÍNEA ES LA MAGIA! Obligamos a la pantalla a mostrar el mensaje AHORA MISMO
        pygame.display.flip()
        # --- RUTAS DE TIPOGRAFÍAS ---
        self.ruta_fuente_reg = os.path.join(obtener_ruta_base(), "assets", "mclow.ttf")
        self.ruta_fuente_bold = os.path.join(obtener_ruta_base(), "assets", "mclow.ttf")
        #self.ruta_fuente_bold.set_bold(True)
        try:
            # Usamos Font en lugar de SysFont para cargar archivos externos
            self.fuente = pygame.font.Font(self.ruta_fuente_bold, 14) 
            self.fuente_tit = pygame.font.Font(self.ruta_fuente_bold, 40) 
        except FileNotFoundError:
            print("[ADVERTENCIA] No se encontró el archivo de la fuente, usando fuente por defecto.")
            self.fuente = pygame.font.SysFont("Consolas", 14, bold=True)
            self.fuente_tit = pygame.font.SysFont("Consolas", 40, bold=True)
        
        # ESTADO INICIAL
        self.estado = "MENU_PRINCIPAL"
        self.inspeccionando_unidad = None
        self.hud_rects = {}
        self.botones_menu = {}
        self.error_msg = ""
        self.error_timer = 0
        
        self.obstaculos = set()
        self.unidades = []
        self.u_activa = None
        self.hover_pos = (0,0)

        self.es_tutorial = False
        self.tutorial_textos = []
        self.tutorial_paso = 0

        # --- VARIABLES DEL MINIMAPA ---
        self.mini_abierto = False
        self.mini_escala = 0.0      # Empieza en 0 (invisible)
        self.mini_vel = 0.15        # Velocidad de la animación (más alto = más rápido)

        # --- Añade esto en el __init__ de tu juego ---
        self.combat_log = ["¡Comienza la batalla táctica!"] # Historial de mensajes
        self.log_abierto = False                            # Estado del log
        self.log_escala = 0.0                               # Animación del log (0.0 a 1.0)
        self.btn_log_rect = pygame.Rect(0, 0, 0, 0)         # Rectángulo del botón
        self.log_scroll_offset = 0
        self.textos_flotantes = []  # Lista global de números de daño activos 
        self.proyectiles_visuales = []
        self.explosiones_visuales = []
        self.ronda_actual = 1 # Empezamos en la ronda 1       
        # Definimos el área del botón (Arriba al centro)
        self.btn_mapa_rect = pygame.Rect(ANCHO // 2 - 60, 10, 120, 35)
        self.btn_v_ventana = pygame.Rect(ANCHO // 2 - 150, 200, 300, 50)
        self.btn_v_completa = pygame.Rect(ANCHO // 2 - 150, 280, 300, 50)
        self.btn_atras = pygame.Rect(ANCHO // 2 - 150, 400, 300, 50)
        self.orden_fijo_hud = []
        # --- SISTEMA DE VOLUMEN ---
        self.volumen_musica = 0.3
        self.volumen_sfx = 0.6
        self.arrastrando_musica = False
        self.arrastrando_sfx = False
    # --- DENTRO DE TicTocoTactics: dibujar_menu_acciones ---
        # =========================================================
        # >>> GESTOR DE ASSETS Y CACHÉ VISUAL <<<
        # =========================================================
        self.assets_originales = {} # Aquí viven las imágenes tal cual vienen del disco duro
        self.assets_escalados = {}  # Aquí viven las versiones ya escaladas al tamaño del tablero
        self.cargar_todos_los_assets()
        self.cargar_todos_los_sonidos()
        self.cambiar_musica("tema_menu.ogg")
        
    def cargar_todos_los_assets(self):
        """Busca en el disco duro y guarda las imágenes maestras en memoria."""
        directorio_base = os.path.dirname(os.path.abspath(__file__))
        
        # Diccionario con todos los archivos que planeas usar: {"nombre_clave": "archivo.png"}
        archivos = {
            "bg_intermedio": "victoria_1.png",
            "bg_derrota": "derrota.png",
            "bg_final": "victoria_2.png",
            "intro_3": "salida_1.png",
            "intro_2": "afiche_2.png",
            "intro_1": "afiche_1.png",
            "fondo_mesa": "WoodTable.png",         # La mesa grande con bordes
            "textura_boton": "WoodTable_Slots.png",# La madera para rellenar
            "ui_pergamino": "Banner.png",          # El grande con bordes (Para después)
            "ui_pergamino_slots": "Banner_Slots.png", # El de relleno (Para el HUD)
            "ui_special": "SpecialPaper.png",       
            "ui_regular": "RegularPaper.png",
            "pastof1": "pastof1.png",
            "tierraf1": "tierraf1.png",
            "arbolf1": "arbolf1.png",
            "rocaf1": "rocaf1.png",
            "pastof2": "pastof2.png",
            "tierraf2": "tierraf2.png",
            "arbolf2": "arbolf2.png",
            "rocaf2": "rocaf2.png",
            "pastof3": "pastof3.png",
            "tierraf3": "tierraf3.png",
            "arbolf3": "arbolf3.png",
            "rocaf3": "rocaf3.png",
            "pastof4": "pastof4.png",
            "tierraf4": "tierraf4V3.png",
            "arbolf4": "arbolf4.png",
            "rocaf4": "rocaf4.png",
            "pastof5": "pastof5.png",
            "tierraf5": "tierraf5.png",
            "arbolf5": "arbolf5.png",
            "rocaf5": "rocaf5.png",
            "bola_fuego": "bola_fuego.png",
            "orbe_oscuro":"orbe_oscuro.png",
            "orbe_mana":"orbe_mana.png",
            "exp_1": "explosion1.png",
            "exp_2": "explosion2.png",
            "exp_3": "explosion3.png",
            "exp_4": "explosion4.png",
            "exp_5": "explosion5.png",
            "exp_6": "explosion6.png",
            "exp_7": "explosion7.png",
            "exp_8": "explosion8.png",
            "retrato_héroe": "retrato_guerrero.png",
            "retrato_soporte": "retrato_soporte.png",
            "retrato_sanadora": "retrato_sanadora.png",
            "retrato_hechicera": "retrato_hechicera.png",
            "retrato_tanque": "retrato_tanque.png",
            "retrato_lacayo": "retrato_lacayo.png",
            "retrato_troll": "retrato_troll.png",
            "retrato_ogro": "retrato_ogro.png",
            "retrato_cultista": "retrato_cultista.png",
            "retrato_acechador": "retrato_acechador.png",
            "retrato_soberano": "retrato_soberano.png",
            "héroe_se": "guerrero_se.png",
            "héroe_so": "guerrero_so.png",
            "héroe_ne": "guerrero_ne.png",
            "héroe_no": "guerrero_no.png",
            "héroe_s": "guerrero_s.png",
            "héroe_n": "guerrero_n.png",
            "héroe_e": "guerrero_e.png",
            "héroe_o": "guerrero_o.png",
            "hechicera_se": "mago_se.png",
            "hechicera_so": "mago_so.png",
            "hechicera_ne": "mago_ne.png",
            "hechicera_no": "mago_no.png",
            "hechicera_s": "mago_s.png",
            "hechicera_n": "mago_n.png",
            "hechicera_e": "mago_e.png",
            "hechicera_o": "mago_o.png",
            "sanadora_se": "sanadora_se.png",
            "sanadora_so": "sanadora_so.png",
            "sanadora_ne": "sanadora_ne.png",
            "sanadora_no": "sanadora_no.png",
            "sanadora_s": "sanadora_s.png",
            "sanadora_n": "sanadora_n.png",
            "sanadora_e": "sanadora_e.png",
            "sanadora_o": "sanadora_o.png",
            "tanque_se": "tanque_se.png",
            "tanque_so": "tanque_so.png",
            "tanque_ne": "tanque_ne.png",
            "tanque_no": "tanque_no.png",
            "tanque_s": "tanque_s.png",
            "tanque_n": "tanque_n.png",
            "tanque_e": "tanque_e.png",
            "tanque_o": "tanque_o.png",
            "soporte_se": "soporte_se.png",
            "soporte_so": "soporte_so.png",
            "soporte_ne": "soporte_ne.png",
            "soporte_no": "soporte_no.png",
            "soporte_s": "soporte_s.png",
            "soporte_n": "soporte_n.png",
            "soporte_e": "soporte_e.png",
            "soporte_o": "soporte_o.png",
            "lacayo_se": "peon_se.png",
            "lacayo_so": "peon_so.png",
            "lacayo_ne": "peon_ne.png",
            "lacayo_no": "peon_no.png",
            "lacayo_s": "peon_s.png",
            "lacayo_n": "peon_n.png",
            "lacayo_e": "peon_e.png",
            "lacayo_o": "peon_o.png",
            "acechador_se": "asesino_se.png",
            "acechador_so": "asesino_so.png",
            "acechador_ne": "asesino_ne.png",
            "acechador_no": "asesino_no.png",
            "acechador_s": "asesino_s.png",
            "acechador_n": "asesino_n.png",
            "acechador_e": "asesino_e.png",
            "acechador_o": "asesino_o.png",
            "troll_se": "troll_se.png",
            "troll_so": "troll_so.png",
            "troll_ne": "troll_ne.png",
            "troll_no": "troll_no.png",
            "troll_s": "troll_s.png",
            "troll_n": "troll_n.png",
            "troll_e": "troll_e.png",
            "troll_o": "troll_o.png",
            "cultista_se": "chaman_se.png",
            "cultista_so": "chaman_so.png",
            "cultista_ne": "chaman_ne.png",
            "cultista_no": "chaman_no.png",
            "cultista_s": "chaman_s.png",
            "cultista_n": "chaman_n.png",
            "cultista_e": "chaman_e.png",
            "cultista_o": "chaman_o.png",
            "ogro_se": "ogro_se.png",
            "ogro_so": "ogro_so.png",
            "ogro_ne": "ogro_ne.png",
            "ogro_no": "ogro_no.png",
            "ogro_s": "ogro_s.png",
            "ogro_n": "ogro_n.png",
            "ogro_e": "ogro_e.png",
            "ogro_o": "ogro_o.png",
            "soberano_se": "soberano_se.png",
            "soberano_so": "soberano_so.png",
            "soberano_ne": "soberano_ne.png",
            "soberano_no": "soberano_no.png",
            "soberano_s": "soberano_s.png",
            "soberano_n": "soberano_n.png",
            "soberano_e": "soberano_e.png",
            "soberano_o": "soberano_o.png",
            # "muro_piedra": "muro.png",   <-- Para cuando hagas tu muro
            # "heroe_base": "heroe.png",   <-- Para cuando hagas tu héroe
        }
        
        for clave, archivo in archivos.items():
            ruta = os.path.join(obtener_ruta_base(), "assets", archivo) # <<< CAMBIO AQUÍ
            try:
                self.assets_originales[clave] = pygame.image.load(ruta).convert_alpha()
            except FileNotFoundError:
                print(f"[GESTOR DE ASSETS] Advertencia: No se encontró '{archivo}'.")
                self.assets_originales[clave] = None

    def obtener_asset(self, clave, ancho_deseado):
        """Escala la imagen manteniendo la proporción y la guarda en caché para máximo rendimiento."""
        img_original = self.assets_originales.get(clave)
        if not img_original: return None
        
        # Creamos una llave única, ej: "suelo_pasto_64"
        llave_cache = f"{clave}_{ancho_deseado}"
        
        # Si la imagen con ese tamaño exacto NO está en el caché, la procesamos
        if llave_cache not in self.assets_escalados:
            w_orig, h_orig = img_original.get_size()
            escala = ancho_deseado / float(w_orig)
            nuevo_alto = int(h_orig * escala)
            
            # smoothscale es un poquito más lento, pero hace que el Pixel Art/Voxel se vea hermoso
            self.assets_escalados[llave_cache] = pygame.transform.smoothscale(img_original, (ancho_deseado, nuevo_alto))
            
        # Si ya estaba (o la acabamos de crear), simplemente la entregamos a velocidad luz
        return self.assets_escalados[llave_cache]

    def obtener_fondo_menu(self, alfa_oscuro=110):
        """Genera el fondo estirado y oscurecido UNA SOLA VEZ y lo guarda en RAM."""
        llave = f"fondo_menu_{ANCHO}_{ALTO}_{alfa_oscuro}"
        if not hasattr(self, 'cache_fondos'): self.cache_fondos = {}
        
        # Si NO está en el caché, hacemos la matemática pesada (Ocurre solo 1 vez)
        if llave not in self.cache_fondos:
            img_fondo = self.assets_originales.get("fondo_mesa")
            fondo_final = pygame.Surface((ANCHO, ALTO))
            
            if img_fondo:
                fondo_estirado = pygame.transform.smoothscale(img_fondo, (ANCHO, ALTO))
                fondo_final.blit(fondo_estirado, (0, 0))
            else:
                fondo_final.fill((30, 35, 50))
                
            overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, alfa_oscuro))
            fondo_final.blit(overlay, (0, 0))
            
            # Lo guardamos en el diccionario para siempre
            self.cache_fondos[llave] = fondo_final
            
        # Devolvemos la imagen ya cocinada a la velocidad de la luz
        return self.cache_fondos[llave]

    def obtener_fondo_pergamino(self, w, h, es_enemigo=False):
        """Genera el pergamino estirado, recortado y teñido UNA SOLA VEZ para los paneles."""
        llave = f"pergamino_{w}_{h}_{es_enemigo}"
        if not hasattr(self, 'cache_paneles'): self.cache_paneles = {}
        
        # Si NO está en caché, hacemos la matemática pesada
        if llave not in self.cache_paneles:
            surf_bg = pygame.Surface((w, h), pygame.SRCALPHA)
            factor = ALTO / 750.0
            
            # 1. El "cortador de galletas" con bordes redondos
            pygame.draw.rect(surf_bg, (255, 255, 255, 255), (0, 0, w, h), border_radius=int(12 * factor))
            
            # 2. Tomamos el pergamino (Asegúrate de que esté registrado como "ui_pergamino")
            img_perg = self.assets_originales.get("ui_pergamino")
            
            if img_perg:
                # Estiramos la imagen a la resolución exacta del panel
                tex = pygame.transform.smoothscale(img_perg, (w, h))
                
                # Tinte mágico: Rojizo si es enemigo, Oscuro/antiguo si es aliado
                if es_enemigo:
                    tex.fill((140, 80, 80), special_flags=pygame.BLEND_RGB_MULT)
                else:
                    tex.fill((110, 110, 120), special_flags=pygame.BLEND_RGB_MULT)
                    
                # Aplicamos la textura recortada a la superficie transparente
                surf_bg.blit(tex, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            else:
                # Respaldo de seguridad por si falta el archivo
                color = (55, 30, 30) if es_enemigo else (45, 50, 70)
                pygame.draw.rect(surf_bg, color, (0, 0, w, h), border_radius=int(12 * factor))
                
            self.cache_paneles[llave] = surf_bg
            
        # Devolvemos la imagen ya lista a la velocidad de la luz
        return self.cache_paneles[llave]

    def obtener_textura_ui(self, w, h, clave_asset, radio=5, hover=False, inactivo=False, tinte_hover=(60, 60, 20), tinte_base=None):
        """Horno universal para crear fondos y botones texturizados con bordes redondos y tintes."""
        llave = f"ui_{clave_asset}_{w}_{h}_{radio}_{hover}_{inactivo}_{tinte_hover}_{tinte_base}"
        if not hasattr(self, 'cache_ui_gen'): self.cache_ui_gen = {}
        
        if llave not in self.cache_ui_gen:
            surf = pygame.Surface((w, h), pygame.SRCALPHA)
            # Cortador de galletas base
            pygame.draw.rect(surf, (255, 255, 255, 255), (0, 0, w, h), border_radius=radio)
            
            img = self.assets_originales.get(clave_asset)
            if img:
                tex = pygame.transform.smoothscale(img, (w, h))
                
                # >>> NUEVO: Tinte base para oscurecer el fondo mágicamente
                if tinte_base:
                    tex.fill(tinte_base, special_flags=pygame.BLEND_RGB_MULT)
                    
                if inactivo:
                    tex.fill((120, 110, 100), special_flags=pygame.BLEND_RGB_MULT)
                elif hover:
                    tex.fill(tinte_hover, special_flags=pygame.BLEND_RGB_ADD)
                
                surf.blit(tex, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            else:
                color = (80, 80, 90) if hover else ((100, 100, 100) if inactivo else (40, 40, 50))
                pygame.draw.rect(surf, color, (0, 0, w, h), border_radius=radio)
                
            self.cache_ui_gen[llave] = surf
        return self.cache_ui_gen[llave]

    def procesar_efectos_visuales(self):
        tiempo_actual = pygame.time.get_ticks()

        # --- 1. PROYECTILES ---
        proyectiles_vivos = []
        for p in self.proyectiles_visuales:
            p['frame_actual'] += 1
            progreso = p['frame_actual'] / p['duracion_frames']
            
            if progreso >= 1.0:
                # Llegó a su destino. Si tiene explosión enlazada, la crea; si no, desaparece en silencio.
                if p.get('frames_explosion'):
                    self.crear_animacion_estatica(p['destino_iso'], p['frames_explosion'])
            else:
                x_actual = p['origen_x'] + (p['destino_x'] - p['origen_x']) * progreso
                y_actual = p['origen_y'] + (p['destino_y'] - p['origen_y']) * progreso
                
                img_proyectil = self.obtener_asset(p['asset'], BALDOSA_W)
                if img_proyectil:
                    rect = img_proyectil.get_rect(center=(int(x_actual), int(y_actual)))
                    self.pantalla.blit(img_proyectil, rect)
                
                proyectiles_vivos.append(p)
                
        self.proyectiles_visuales = proyectiles_vivos

        # --- 2. ANIMACIONES ESTÁTICAS (Explosiones, Novas, Curaciones) ---
        explosiones_vivas = []
        for exp in self.explosiones_visuales:
            indice_frame = int(exp['frame_actual'])
            nombre_asset = exp['frames'][indice_frame]
            
            # >>> NUEVO: En lugar de BALDOSA_W fijo, usamos su tamaño guardado
            ancho_final = exp.get('tamano', BALDOSA_W)
            img_exp = self.obtener_asset(nombre_asset, ancho_final)
            
            if img_exp:
                rect = img_exp.get_rect(center=(int(exp['x']), int(exp['y'])))
                self.pantalla.blit(img_exp, rect)
            
            exp['frame_actual'] += exp['velocidad_animacion']
            
            if int(exp['frame_actual']) < len(exp['frames']):
                explosiones_vivas.append(exp)
                
        self.explosiones_visuales = explosiones_vivas

    def lanzar_proyectil(self, origen_iso, destino_iso, asset_proy, duracion_frames, frames_exp=None):
        """Dispara un proyectil basado en fotogramas para sincronización perfecta."""
        px_origen, py_origen = proyectar(*origen_iso)
        px_destino, py_destino = proyectar(*destino_iso)
        
        self.proyectiles_visuales.append({
            'duracion_frames': duracion_frames,
            'frame_actual': 0, # Inicia en el fotograma 0
            'origen_x': px_origen, 'origen_y': py_origen - 30,
            'destino_x': px_destino, 'destino_y': py_destino - 30,
            'destino_iso': destino_iso,
            'asset': asset_proy,
            'frames_explosion': frames_exp
        })

    def crear_animacion_estatica(self, coord_iso, frames_anim, velocidad=0.25, tamano=None):
        """Reproduce una secuencia de imágenes con tamaño personalizado."""
        px, py = proyectar(*coord_iso)
        
        # SI NO LE PASAS TAMAÑO, POR DEFECTO USA EL DE UNA BALDOSA
        if tamano is None:
            tamano = BALDOSA_W
        
        self.explosiones_visuales.append({
            'x': px,
            'y': py - 30,
            'frames': frames_anim,
            'frame_actual': 0.0,
            'velocidad_animacion': velocidad,
            'tamano': tamano # <<< GUARDAMOS EL TAMAÑO AQUÍ
        })

    def cargar_todos_los_sonidos(self):
        """Busca en el disco duro y guarda los audios en memoria RAM."""
        self.sfx_cache = {}
        directorio_base = os.path.dirname(os.path.abspath(__file__))
        
        # Diccionario con tus archivos exactos: {"nombre_clave": "archivo.wav"}
        archivos_sfx = {
            "sfx_ataque": "embestida.wav",
            "sfx_brinco": "brinco.wav",
            "sfx_magia": "atq_magico.wav",
            "sfx_buffo": "buffo.wav",
            "sfx_debuffo": "debuffo.wav",
            "sfx_click_menu": "click_menu.wav",
            "sfx_papel": "papel.wav",
        }
        for clave, archivo in archivos_sfx.items():
            ruta = os.path.join(obtener_ruta_base(), "assets", archivo) # <<< CAMBIO AQUÍ
            try:
                sonido = pygame.mixer.Sound(ruta)
                sonido.set_volume(self.volumen_sfx) # Le bajamos un poco el volumen para que no aturda
                self.sfx_cache[clave] = sonido
            except FileNotFoundError:
                print(f"[GESTOR DE AUDIO] Advertencia: No se encontró '{archivo}'.")
                self.sfx_cache[clave] = None

    def cambiar_musica(self, nombre_archivo):
        """Cambia la pista musical con un desvanecimiento suave (fadeout)."""
        ruta_musica = os.path.join(obtener_ruta_base(), "assets", nombre_archivo)
        try:
            # Si ya hay música sonando, hacemos que se apague suavemente en 1 segundo (1000ms)
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.fadeout(1000) 
            
            pygame.mixer.music.load(ruta_musica)
            pygame.mixer.music.set_volume(self.volumen_musica) # Volumen bajito para que destaquen los efectos
            pygame.mixer.music.play(loops=-1)  # -1 significa bucle infinito
        except Exception as e:
            print(f"[GESTOR DE AUDIO] Advertencia música ({nombre_archivo}): {e}")

    def reproducir_sfx(self, clave):
        """Busca el sonido en el caché y lo reproduce instantáneamente."""
        if hasattr(self, 'sfx_cache') and clave in self.sfx_cache and self.sfx_cache[clave]:
            self.sfx_cache[clave].play()

    def calcular_eficiencia_jugador(self):
        # 1. Variables actuales vs Variables máximas
        aliados_vivos = [u for u in self.unidades if u.equipo == 'aliado']
        
        # Si ya perdió, la eficiencia es 0
        if not aliados_vivos: return 0
        
        hp_actual = sum(u.hp for u in aliados_vivos)
        hp_maximo = sum(u.hp_max for u in aliados_vivos) # Necesitaremos guardar el hp_max en la clase
        
        mana_actual = sum(getattr(u, 'mana', 0) for u in aliados_vivos)
        mana_maximo = sum(getattr(u, 'mana_max', 1) for u in aliados_vivos) # Evitamos dividir por 0
        
        # Asumiendo que guardamos con cuántos aliados y objetos empezamos el nivel
        total_aliados_inicio = 5 
        objetos_actuales = len(self.inventario_jugador) # Tu futura lista de items
        objetos_inicio = 3 # Cuántos items le das al empezar
        
        # 2. Calcular los porcentajes individuales (de 0.0 a 1.0)
        pct_vida = hp_actual / hp_maximo
        pct_mana = mana_actual / mana_maximo
        pct_unidades = len(aliados_vivos) / total_aliados_inicio
        pct_objetos = objetos_actuales / objetos_inicio if objetos_inicio > 0 else 1.0
        
        # 3. Aplicar los pesos matemáticos para sacar la nota sobre 100
        puntuacion = (pct_vida * 40) + (pct_mana * 20) + (pct_unidades * 25) + (pct_objetos * 15)
        
        return int(puntuacion)

    def evaluar_dificultad(self):
        """Calcula el rendimiento del jugador con mayor sensibilidad."""
        aliados_vivos = [u for u in self.unidades if u.equipo == 'aliado']
        enemigos_vivos = [u for u in self.unidades if u.equipo == 'enemigo']
        
        if not aliados_vivos: return "ESTÁNDAR"
            
        # 1. CÁLCULO DE RECURSOS (Jugador)
        hp_actual = sum(u.hp for u in aliados_vivos)
        hp_max = sum(u.max_hp for u in aliados_vivos)
        pct_vida = hp_actual / hp_max if hp_max > 0 else 0
        
        mana_actual = sum(getattr(u, 'mana', 0) for u in aliados_vivos)
        mana_max = sum(getattr(u, 'mana_max', 1) for u in aliados_vivos)
        pct_mana = mana_actual / mana_max if mana_max > 0 else 0
        
        # 2. CÁLCULO DE AMENAZA (Enemigos)
        # Si no existe la variable de inicio, asumimos un máximo histórico seguro
        total_enemigos_historico = getattr(self, 'total_enemigos_inicio', 4)
        total_enemigos_historico = max(total_enemigos_historico, len(enemigos_vivos))
        enemigos_muertos = total_enemigos_historico - len(enemigos_vivos)
        
        hp_enemigos_actual = sum(u.hp for u in enemigos_vivos)
        hp_enemigos_max = sum(u.max_hp for u in enemigos_vivos)
        pct_vida_enemiga = hp_enemigos_actual / hp_enemigos_max if hp_enemigos_max > 0 else 0
        
        # 3. FÓRMULA MÁS AGRESIVA
        # Ahora matar enemigos suma puntos directos a tu nota de eficiencia
        puntuacion = (pct_vida * 45) + (pct_mana * 25) + 20 + (enemigos_muertos * 15)
        
        # 4. DETERMINAR NIVEL CRUDO
        # Rebajamos el umbral para que pase a Implacable más rápido
        if pct_vida_enemiga >= 0.95 and enemigos_muertos == 0:
            nivel_crudo = 1 # Calentamiento inicial
        elif puntuacion >= 70:
            nivel_crudo = 2 # Implacable (Bajó de 75 a 70)
        elif puntuacion >= 40:
            nivel_crudo = 1 # Estándar
        else:
            nivel_crudo = 0 # Torpe
            
        # 5. APLICAR MEMORIA
        if nivel_crudo == 2 and getattr(self, 'suelo_dificultad', 0) < 1:
            self.suelo_dificultad = 1
            
        nivel_final = max(nivel_crudo, getattr(self, 'suelo_dificultad', 0))
        estrategias = {0: "TORPE", 1: "ESTÁNDAR", 2: "IMPLACABLE"}
        
        return estrategias[nivel_final]

    def procesar_ia_llm(self):
        """Gestiona la petición a la API y el vaciado de la cola de 2 acciones."""
        if getattr(self, "ia_pensando", False): return 
        enemigo = self.u_activa

        # 1. EJECUCIÓN DE LA COLA: Si ya tiene su plan de 2 acciones, saca la primera
        if hasattr(enemigo, 'cola_acciones') and enemigo.cola_acciones:
            accion_actual = enemigo.cola_acciones.pop(0)
            self.ejecutar_accion_ia(enemigo, accion_actual)
            return

        # 2. ESCUDO ANTI-BUCLE
        if enemigo.ap <= 0 or getattr(enemigo, 'plan_completo', False):
            enemigo.ap = 0
            enemigo.plan_completo = False
            
            # >>> FIX: Llamamos a la limpieza oficial del motor
            self.finalizar_turno() 
            return

        # 3. PETICIÓN A LA NUBE (Solo pasa 1 vez por turno)
        self.ia_pensando = True
        enemigo.plan_completo = True # Bandera de seguridad
        
        # =========================================================
        # >>> LA MATEMÁTICA PREVIA (Para facilitarle la vida al LLM) <<<
        # =========================================================
        aliados_jugador = []
        for u in self.unidades:
            if u.equipo == 'aliado':
                # Calculamos a cuántas casillas está exactamente de nuestro enemigo
                dist = max(abs(enemigo.x - u.x), abs(enemigo.y - u.y))
                aliados_jugador.append({
                    "nombre": u.nombre, "x": u.x, "y": u.y, "hp": u.hp, 
                    "distancia_a_ti": dist, # <<< AQUÍ ESTÁ TU DATO MÁGICO
                    "estados": [b.get('subtipo') for b in u.buffs]
                })

        tropa_enemiga = []
        for u in self.unidades:
            if u.equipo == 'enemigo':
                dist = max(abs(enemigo.x - u.x), abs(enemigo.y - u.y))
                tropa_enemiga.append({
                    "nombre": u.nombre, "x": u.x, "y": u.y, "hp": u.hp, "hp_max": u.max_hp, 
                    "distancia_a_ti": dist, # <<< TAMBIÉN PARA CURAR A SUS AMIGOS
                    "estados": [b.get('subtipo') for b in u.buffs]
                })

        skills_enemigo = enemigo.plantilla.get("skills", [])
        skills_disponibles = [{"idx": i, "nombre": s["nombre"], "rango": s["rng"], "tipo": s["tipo"]} for i, s in enumerate(skills_enemigo) if enemigo.mana >= s.get("costo_mana", 0)]

        nombre_limpio = enemigo.nombre.split(" Lv.")[0]
        self.combat_log.append(f"... {nombre_limpio} planea su estrategia ({self.evaluar_dificultad()}) ...")

        # Ahora el contexto que viaja a Google lleva la distancia exacta
        contexto_turno = {
            "estrategia_asignada": self.evaluar_dificultad(),
            "enemigo_activo": {"nombre": enemigo.nombre, "x": enemigo.x, "y": enemigo.y, "mana": enemigo.mana, "rango_basico": enemigo.rng, "estados": [b.get('subtipo') for b in enemigo.buffs]},
            "aliados_jugador": aliados_jugador, 
            "tropa_enemiga": tropa_enemiga, 
            "habilidades": skills_disponibles
        }

        def tarea_api():
            # =================================================================
            # >>> EL ESCUDO ANTI-503 (Función de reintento inteligente) <<<
            # =================================================================
            def invocar_con_reintentos(contexto_str, max_intentos=3):
                ultimo_error = None
                for intento in range(max_intentos):
                    try:
                        return self.cadena_ia.invoke({"contexto": contexto_str})
                    except Exception as e:
                        ultimo_error = e
                        mensaje_error = str(e)
                        # Si es error de saturación temporal, esperamos 2 segundos y repetimos
                        if "503" in mensaje_error or "429" in mensaje_error:
                            print(f"[LLM] Servidor saturado (503/429). Reintentando en 2s... (Intento {intento+1}/{max_intentos})")
                            time.sleep(2)
                        else:
                            # Si es otro error (ej. se acabaron los tokens reales), rompemos el bucle de inmediato
                            raise e
                # Si falló 3 veces seguidas por saturación, lanzamos el error para que rote la llave
                raise ultimo_error

            try:
                # 1. INTENTO NORMAL (Ahora protegido por el escudo)
                decision = invocar_con_reintentos(json.dumps(contexto_turno))
                
                plan = decision.get("plan", [])
                if plan:
                    enemigo.cola_acciones = plan
                else:
                    enemigo.ap = 0
                    
            except Exception as e:
                print(f"[LLM] Falló la conexión con la API actual: {e}")
                
                # 2. ROTACIÓN DE LLAVES
                self.indice_llave_actual += 1
                if self.indice_llave_actual < len(LLAVES_GEMINI):
                    print(f"[LLM] Cambiando a la API KEY de respaldo #{self.indice_llave_actual + 1}...")
                    
                    # Intercambiamos la llave en el cerebro de Python
                    os.environ["GOOGLE_API_KEY"] = LLAVES_GEMINI[self.indice_llave_actual]
                    
                    try:
                        # Destruimos la conexión vieja y forzamos a LangChain a conectarse con la nueva llave
                        if hasattr(self, 'cadena_ia'): del self.cadena_ia
                        self.conectar_ia()
                        
                        # 3. REINTENTO CON LA LLAVE NUEVA (También protegido por el escudo)
                        decision = invocar_con_reintentos(json.dumps(contexto_turno))
                        
                        plan = decision.get("plan", [])
                        if plan: enemigo.cola_acciones = plan
                        else: enemigo.ap = 0
                        return # Éxito en el reintento, salimos vivos
                        
                    except Exception as e2:
                        print(f"[LLM] La llave de respaldo también falló: {e2}")
                
                # 4. FALLO TOTAL (Si todas las llaves fallan o se cae el WiFi de la universidad)
                print("[LLM] Todas las llaves murieron o no hay Internet. Forzando IA Básica offline...")
                self.combat_log.append(f"({nombre_limpio} desconectado de la red. IA Básica activada.)")
                
                self.usa_ia_llm = False # Apagamos el LLM definitivamente para esta partida
                enemigo.ap = 0 # Le cancelamos las acciones por este turno para no colgar el motor
                
            finally:
                self.ia_pensando = False
                self.estado = "IA"

        hilo_ia = threading.Thread(target=tarea_api)
        hilo_ia.start()

    def procesar_ia_basica(self):
        """IA Local Táctica con Árbol de Decisiones de Alta Prioridad."""
        enemigo = self.u_activa

        # 1. EJECUCIÓN DE LA COLA: Si ya tiene su plan de 2 acciones, saca la primera
        if hasattr(enemigo, 'cola_acciones') and enemigo.cola_acciones:
            accion_actual = enemigo.cola_acciones.pop(0)
            self.ejecutar_accion_ia(enemigo, accion_actual)
            return

        # 2. ESCUDO ANTI-BUCLE
        if enemigo.ap <= 0 or getattr(enemigo, 'plan_completo', False):
            enemigo.ap = 0
            enemigo.plan_completo = False
            # >>> FIX: Llamamos a la limpieza oficial del motor para que no se congele
            self.finalizar_turno() 
            return

        # 3. PLANIFICACIÓN DEL TURNO
        enemigo.plan_completo = True
        nombre_limpio = enemigo.nombre.split(" Lv.")[0]
        self.combat_log.append(f"({nombre_limpio} analiza la situación...)")

        aliados = [u for u in self.unidades if u.equipo == 'aliado']
        enemigos = [u for u in self.unidades if u.equipo == 'enemigo']
        if not aliados:
            enemigo.ap = 0
            return

        # --- HERRAMIENTAS DE LA IA ---
        skills_enemigo = enemigo.plantilla.get("skills", [])
        
        # >>> FIX MÁGICO 1: Obtenemos el índice ORIGINAL para evitar el bug del maná
        def obtener_skill(tipo):
            for orig_idx, s in enumerate(skills_enemigo):
                if s["tipo"] == tipo and enemigo.mana >= s.get("costo_mana", 0): 
                    return orig_idx, s
            return None, None

        # >>> FIX MÁGICO 2: LA IA AHORA VE LOS ESCUDOS DESDE LEJOS
        def tiene_escudo(unidad):
            # Devuelve 1 si la unidad tiene escudo, 0 si está desprotegida
            return 1 if any(b.get("subtipo") == "escudo" for b in unidad.buffs) else 0

        # Orden de Prioridad de Asesinato (Foco a los frágiles/soportes primero)
        orden_kill = {"Sanadora": 1, "Hechicera": 2, "Soporte": 3, "Héroe": 4, "Tanque": 5}
        
        # Al poner 'tiene_escudo(a)' de primero, cualquier aliado con escudo 
        # se va al fondo de la lista ignorando por completo si es frágil o valioso.
        aliados_por_foco = sorted(aliados, key=lambda a: (
            tiene_escudo(a), 
            orden_kill.get(a.nombre.split(" Lv.")[0], 99), 
            max(abs(enemigo.x - a.x), abs(enemigo.y - a.y))
        ))

        # Variables de decisión final
        objetivo_final = None
        accion_final = "atacar"
        skill_idx_final = None
        decidido = False

        # =====================================================================
        # >>> EL ÁRBOL DE DECISIONES (De Mayor a Menor Prioridad) <<<
        # =====================================================================

        # 0. REGLA SUPREMA: EL PROVOCAR DEL TANQUE
        provocacion = next((b for b in enemigo.buffs if b.get('subtipo') == 'provocado'), None)
        if provocacion and provocacion.get('target') in aliados:
            objetivo_final = provocacion['target']
            idx_ataque, _ = obtener_skill("ataque")
            if idx_ataque is not None:
                accion_final = "habilidad"; skill_idx_final = idx_ataque
            decidido = True

        # 1. LA IRA DEL SOBERANO (IA Exclusiva para el Jefe Final)
        if not decidido and "Soberano" in enemigo.nombre:
            # A) Prioridad Máxima: Aniquilación (AoE)
            idx_aoe, skill_aoe = obtener_skill("aoe")
            if idx_aoe is not None:
                mejor_centro, max_hits = None, 0
                for centro in aliados:
                    hits = sum(1 for a in aliados if max(abs(a.x - centro.x), abs(a.y - centro.y)) <= skill_aoe.get("rng_aoe", 1))
                    if hits > max_hits: max_hits = hits; mejor_centro = centro
                
                if max_hits >= 2: # El jefe usa AoE siempre que pueda atrapar a 2 o más
                    objetivo_final = mejor_centro
                    accion_final = "habilidad"; skill_idx_final = idx_aoe
                    decidido = True
            
            # B) Cacería Implacable (Si no usa AoE)
            if not decidido:
                # Prioridad: alguien sin escudo que esté cerca y sea débil
                candidatos = sorted(aliados, key=lambda a: (tiene_escudo(a), a.hp))
                objetivo_final = candidatos[0]
                
                idx_debuff, _ = obtener_skill("debuff")
                idx_ataque, _ = obtener_skill("ataque")
                
                tiene_debuff = any(b.get("subtipo") == "bajar_atk" for b in objetivo_final.buffs)
                
                # Si no tiene mana para nada, forzamos ataque básico
                if idx_debuff is None and idx_ataque is None:
                    accion_final = "atacar"
                elif idx_debuff is not None and not tiene_debuff and random.random() > 0.4:
                    accion_final = "habilidad"; skill_idx_final = idx_debuff
                elif idx_ataque is not None:
                    accion_final = "habilidad"; skill_idx_final = idx_ataque
                else:
                    accion_final = "atacar"
                decidido = True

        # 2. REMATAR (Vida <= 40%, SIN escudo Y que alcance a pegarle ESTE turno)
        if not decidido:
            idx_ataque, skill_ataque = obtener_skill("ataque")
            rango_ataque = skill_ataque.get("rng", 1) if skill_ataque else enemigo.rng
            
            para_rematar = [a for a in aliados if a.hp <= a.max_hp * 0.40 and tiene_escudo(a) == 0]
            
            # Filtramos para ver a quiénes SÍ llegamos con (Movimiento + Rango)
            alcanzables = [a for a in para_rematar if max(abs(enemigo.x - a.x), abs(enemigo.y - a.y)) <= (enemigo.mov + rango_ataque)]
            
            if alcanzables:
                alcanzables.sort(key=lambda a: a.hp) # Va por el que tenga menos vida de los alcanzables
                objetivo_final = alcanzables[0]
                if idx_ataque is not None:
                    accion_final = "habilidad"; skill_idx_final = idx_ataque
                decidido = True

        # 3. MODO PÁNICO INTELIGENTE (Coteja distancia con la lista de prioridad)
        if not decidido:
            total_enemigos_inicio = getattr(self, 'total_enemigos_inicio', 3) 
            if len(enemigos) <= (total_enemigos_inicio / 2.0):
                
                idx_ataque, skill_ataque = obtener_skill("ataque")
                rango_ataque = skill_ataque.get("rng", 1) if skill_ataque else enemigo.rng
                
                objetivo_alcanzable = None
                
                # 1. Recorremos la lista de prioridades (Sanadora -> Hechicera -> etc...)
                # (Nota: aliados_por_foco ya mandó a los que tienen escudo al final de la lista)
                for candidato in aliados_por_foco:
                    distancia = max(abs(enemigo.x - candidato.x), abs(enemigo.y - candidato.y))
                    
                    # 2. ¿Llegamos a pegarle en este preciso turno?
                    if distancia <= (enemigo.mov + rango_ataque):
                        objetivo_alcanzable = candidato
                        break # ¡Encontró a su víctima ideal! Deja de revisar la lista.
                
                # 3. Asignación de la decisión
                if objetivo_alcanzable:
                    objetivo_final = objetivo_alcanzable
                else:
                    # 4. Si no llega a NINGUNO para hacer daño hoy, camina al más cercano y ya.
                    aliados_cercanos = sorted(aliados, key=lambda a: max(abs(enemigo.x - a.x), abs(enemigo.y - a.y)))
                    objetivo_final = aliados_cercanos[0]
                
                if idx_ataque is not None: 
                    accion_final = "habilidad"; skill_idx_final = idx_ataque
                else:
                    accion_final = "atacar"
                decidido = True

        # 4. USO TÁCTICO DE ÁREAS (Subimos su prioridad)
        if not decidido:
            idx_aoe, skill_aoe = obtener_skill("aoe")
            if idx_aoe is not None:
                mejor_centro = None
                max_hits = 0
                for centro in aliados:
                    hits = sum(1 for a in aliados if max(abs(a.x - centro.x), abs(a.y - centro.y)) <= skill_aoe.get("rng_aoe", 1))
                    if hits > max_hits: max_hits = hits; mejor_centro = centro
                        
                if max_hits >= 3: # Un Ogro no dudará en aplastar a 3 personajes juntos
                    objetivo_final = mejor_centro
                    accion_final = "habilidad"; skill_idx_final = idx_aoe
                    decidido = True

        # 5. CURACIÓN DE EMERGENCIA (Vida Aliada <= 40%)
        if not decidido:
            idx_cura, skill_cura = obtener_skill("cura")
            if idx_cura is not None:
                para_curar = [e for e in enemigos if e.hp <= e.max_hp * 0.40]
                if para_curar:
                    para_curar.sort(key=lambda e: e.hp)
                    objetivo_cura = para_curar[0]
                    distancia = max(abs(enemigo.x - objetivo_cura.x), abs(enemigo.y - objetivo_cura.y))
                    if distancia <= skill_cura.get("rng", 1): 
                        objetivo_final = objetivo_cura
                        accion_final = "habilidad"; skill_idx_final = idx_cura
                        decidido = True

        # 6. BUFFEAR A LA VANGUARDIA
        if not decidido:
            idx_buff, skill_buff = obtener_skill("buff")
            if idx_buff is not None:
                subtipo = skill_buff.get("subtipo")
                candidatos_buff = [e for e in enemigos if e != enemigo and "Cultista" not in e.nombre and not any(b.get('subtipo') == subtipo for b in e.buffs)]
                if candidatos_buff:
                    candidatos_buff.sort(key=lambda e: getattr(e, 'atk_total', e.atk), reverse=True)
                    objetivo_final = candidatos_buff[0]
                    accion_final = "habilidad"; skill_idx_final = idx_buff
                    decidido = True

        # 7. DEBUFFEAR A LA AMENAZA (Prioridad reducida)
        if not decidido:
            idx_debuff, skill_debuff = obtener_skill("debuff")
            if idx_debuff is not None and enemigo.hp >= enemigo.max_hp * 0.60:
                subtipo = skill_debuff.get("subtipo")
                candidatos_debuff = [a for a in aliados if not any(b.get('subtipo') == subtipo for b in a.buffs)]
                if candidatos_debuff:
                    candidatos_debuff.sort(key=lambda a: getattr(a, 'atk_total', a.atk), reverse=True)
                    objetivo_debuff = candidatos_debuff[0]
                    distancia = max(abs(enemigo.x - objetivo_debuff.x), abs(enemigo.y - objetivo_debuff.y))
                    if distancia <= skill_debuff.get("rng", 1): 
                        objetivo_final = objetivo_debuff
                        accion_final = "habilidad"; skill_idx_final = idx_debuff
                        decidido = True

        # 8. COMPORTAMIENTO POR DEFECTO (El Rompe-Escudos Ciego)
        if not decidido:
            # NO importa si tienen escudo, va ciegamente a por el más cercano en el tablero
            aliados_cercanos = sorted(aliados, key=lambda a: max(abs(enemigo.x - a.x), abs(enemigo.y - a.y)))
            
            objetivo_final = aliados_cercanos[0]
            idx_ataque, _ = obtener_skill("ataque")
            
            if idx_ataque is not None:
                accion_final = "habilidad"; skill_idx_final = idx_ataque
            else:
                accion_final = "atacar"
            decidido = True

        # =====================================================================
        # >>> REVISIÓN TÁCTICA DE ESCUDOS <<<
        # =====================================================================
        if objetivo_final and accion_final == "habilidad" and skill_idx_final is not None:
            tipo_skill = skills_enemigo[skill_idx_final].get("tipo")
            
            # Si el enemigo planea usar un hechizo de daño (unitarget o área)
            if tipo_skill in ["ataque", "aoe"]:
                tiene_escudo_obj = any(b.get("subtipo") == "escudo" for b in objetivo_final.buffs)
                
                if tiene_escudo_obj:
                    accion_final = "atacar"
                    skill_idx_final = None
                    self.combat_log.append(f"({nombre_limpio} nota el escudo de {objetivo_final.nombre.split(' Lv.')[0]} y decide no gastar maná)")

        # =====================================================================
        # >>> CONSTRUIR LA COLA DE 2 ACCIONES <<<
        # =====================================================================
        distancia_obj = max(abs(enemigo.x - objetivo_final.x), abs(enemigo.y - objetivo_final.y))
        rango_necesario = enemigo.rng
        tipo_skill_elegida = None
        
        if accion_final == "habilidad" and skill_idx_final is not None:
            rango_necesario = skills_enemigo[skill_idx_final].get("rng", 1)
            tipo_skill_elegida = skills_enemigo[skill_idx_final].get("tipo")

        plan = []
        
        if distancia_obj > rango_necesario:
            # Acción 1: Camina para acercarse
            plan.append({"objetivo": [objetivo_final.x, objetivo_final.y], "accion": "moverse", "habilidad_idx": None})
            # Acción 2: Lanza el hechizo / Ataca
            plan.append({"objetivo": [objetivo_final.x, objetivo_final.y], "accion": accion_final, "habilidad_idx": skill_idx_final})
        else:
            # Ya está a rango
            # Acción 1: Lanza el hechizo / Ataca
            plan.append({"objetivo": [objetivo_final.x, objetivo_final.y], "accion": accion_final, "habilidad_idx": skill_idx_final})
            
            # Acción 2: Depende de lo que hizo en la Acción 1
            if tipo_skill_elegida in ["buff", "debuff", "cura"]:
                # ¡NO repetir magias de apoyo 2 veces! Que su segunda acción sea un ataque al héroe más cercano que NO tenga escudo.
                aliados_cercanos = sorted(aliados, key=lambda a: (tiene_escudo(a), max(abs(enemigo.x - a.x), abs(enemigo.y - a.y))))
                if aliados_cercanos:
                    obj_secundario = aliados_cercanos[0]
                    plan.append({"objetivo": [obj_secundario.x, obj_secundario.y], "accion": "atacar", "habilidad_idx": None})
            else:
                # Si era un ataque físico o AoE (daño), puede golpear 2 veces seguidas
                plan.append({"objetivo": [objetivo_final.x, objetivo_final.y], "accion": accion_final, "habilidad_idx": skill_idx_final})

        # Inyectamos el plan en su cerebro y pasamos el turno al motor físico
        enemigo.cola_acciones = plan
        self.estado = "IA"

    def ejecutar_accion_ia(self, enemigo, accion_dict):
        """Procesa una única acción de la cola. Aplica A* calculando el rango en cada paso real."""
        obj_coords = accion_dict.get("objetivo")
        accion_original = accion_dict.get("accion", "atacar") 
        skill_idx = accion_dict.get("habilidad_idx")
        skills_enemigo = enemigo.plantilla.get("skills", [])
        nombre_limpio = enemigo.nombre.split(" Lv.")[0]

        if not obj_coords:
            enemigo.ap -= 1
            self.estado = "ANIMANDO"
            self.espera_ia = 90 
            return

        obj_x, obj_y = obj_coords[0], obj_coords[1]
        
        # --- REGLA DE PROVOCACIÓN ---
        provocacion = next((b for b in enemigo.buffs if b.get('subtipo') == 'provocado'), None)
        if provocacion and provocacion.get('target') in self.unidades:
            tanque = provocacion['target']
            obj_x, obj_y = tanque.x, tanque.y
            if accion_original == "habilidad" and skill_idx is not None and skills_enemigo:
                if skills_enemigo[skill_idx]["tipo"] in ["cura", "buff"]:
                    accion_original = "atacar" 
                    skill_idx = None
            self.combat_log.append(f"({nombre_limpio} está provocado por {tanque.nombre.split(' Lv.')[0]})")

        print(f"\n[MOTOR] {nombre_limpio} intenta: {accion_original} en [{obj_x}, {obj_y}]")

        # =========================================================
        # >>> ESCUDO: AUTO-APUNTADO <<<
        # =========================================================
        es_aoe = False
        if accion_original == "habilidad" and skill_idx is not None and 0 <= skill_idx < len(skills_enemigo):
            if skills_enemigo[skill_idx]["tipo"] == "aoe" or skills_enemigo[skill_idx].get("rng_aoe", 0) > 0: 
                es_aoe = True

        if accion_original in ["atacar", "habilidad"] and not es_aoe:
            t_real = next((u for u in self.unidades if u.x == obj_x and u.y == obj_y), None)
            equipo_target = 'enemigo' if (accion_original == "habilidad" and skill_idx is not None and skills_enemigo[skill_idx]["tipo"] in ["cura", "buff"]) else 'aliado'
            
            if not t_real or t_real.equipo != equipo_target:
                validos = [u for u in self.unidades if u.equipo == equipo_target]
                if validos:
                    validos.sort(key=lambda u: max(abs(enemigo.x - u.x), abs(enemigo.y - u.y)))
                    obj_x, obj_y = validos[0].x, validos[0].y
                    print(f"[MOTOR] El LLM falló la coordenada. Auto-apuntando a [{obj_x}, {obj_y}]")

        # =========================================================
        # >>> LÓGICA DE DISTANCIA REAL Y OBSTÁCULOS <<<
        # =========================================================
        distancia_geometrica = max(abs(enemigo.x - obj_x), abs(enemigo.y - obj_y))
        rango_necesario = enemigo.rng
        habilidad_elegida = None
        
        if accion_original == "habilidad" and skill_idx is not None and 0 <= skill_idx < len(skills_enemigo):
            habilidad_elegida = skills_enemigo[skill_idx]
            rango_necesario = habilidad_elegida["rng"]

        accion_final = accion_original
        ruta_final = []

        if distancia_geometrica > rango_necesario:
            accion_final = "moverse"
            print(f"[MOTOR] Fuera de rango (Geométrica: {distancia_geometrica} > Rango: {rango_necesario}). Trazando ruta A*...")
            
            unidades_obstaculo = {(u.x, u.y) for u in self.unidades if u != enemigo and (u.x, u.y) != (obj_x, obj_y)}
            ocupados = self.obstaculos | unidades_obstaculo
            
            ruta = a_estrella((enemigo.x, enemigo.y), (obj_x, obj_y), ocupados)
            if not ruta: 
                ruta = a_estrella((enemigo.x, enemigo.y), (obj_x, obj_y), self.obstaculos)

            if ruta:
                pasos_necesarios_ruta = 0
                for paso in ruta:
                    # >>> FIX MÁGICO: Sumamos el paso PRIMERO antes de hacer el freno <<<
                    pasos_necesarios_ruta += 1 
                    
                    dist_desde_paso = max(abs(paso[0] - obj_x), abs(paso[1] - obj_y))
                    if dist_desde_paso <= rango_necesario:
                        break # ¡Ahora sí romperá el bucle contando correctamente el último paso!
                
                pasos_a_dar = min(enemigo.mov, pasos_necesarios_ruta)
                ruta_final = ruta[:pasos_a_dar]

                # =========================================================
                # >>> MEGA-SEGURO ANTI-SOLAPAMIENTO <<<
                # Si la casilla final donde planea detenerse YA tiene alguien,
                # da un paso atrás en la ruta hasta encontrar una casilla libre.
                # =========================================================
                while ruta_final:
                    celda_destino = ruta_final[-1]
                    alguien_ocupando = next((u for u in self.unidades if u.x == celda_destino[0] and u.y == celda_destino[1]), None)
                    if alguien_ocupando:
                        ruta_final.pop() # Eliminamos el mal paso y probamos el anterior
                    else:
                        break # Casilla limpia, salimos del seguro

        # =========================================================
        # >>> EJECUCIÓN FÍSICA <<<
        # =========================================================
        if accion_final == "moverse":
            if ruta_final:
                enemigo.camino_anim = ruta_final
                enemigo.moviendose = True
                self.combat_log.append(f"({nombre_limpio} avanza {len(ruta_final)} pasos hacia su objetivo)")
            else:
                self.combat_log.append(f"({nombre_limpio} no encuentra un camino al objetivo)")
                
            enemigo.ap -= 1 

        else: 
            # ---> ATAQUE O HABILIDAD (YA ESTÁ EN RANGO PERFECTO) <---
            enemigo.mirar_hacia(obj_x, obj_y)
            
            if accion_original == "habilidad" and habilidad_elegida:
                if enemigo.mana >= habilidad_elegida.get("costo_mana", 0):
                    # 1. Gastamos recursos de la IA
                    enemigo.ap -= habilidad_elegida.get("costo", 1)
                    enemigo.mana -= habilidad_elegida.get("costo_mana", 0)
                    print(f"[MOTOR] Ejecuta habilidad: {habilidad_elegida['nombre']}")
                    
                    # 2. Definimos el objetivo y el paquete
                    if habilidad_elegida["tipo"] == "aoe" or habilidad_elegida.get("rng_aoe", 0) > 0:
                        objetivo_real = (obj_x, obj_y)
                        tipo_paquete = 'habilidad_aoe'
                    else:
                        objetivo_real = next((u for u in self.unidades if u.x == obj_x and u.y == obj_y), None)
                        tipo_paquete = 'habilidad'
                        
                    if objetivo_real:
                        paquete = {'tipo': tipo_paquete, 'atacante': enemigo, 'skill': habilidad_elegida, 'objetivo': objetivo_real}
                        
                        # 3. Sonidos Dobles para la IA
                        anim = habilidad_elegida.get("animacion", "brinco")
                        sfx_1 = "sfx_brinco" if anim == "brinco" else None
                        sfx_2 = habilidad_elegida.get("sfx_impacto", "sfx_magia")
                        
                        # 4. Disparamos la animación del enemigo
                        enemigo.activar_animacion_visual(anim, obj_x, obj_y, sfx_inicio=sfx_1, sfx_impacto=sfx_2, paquete=paquete)
                else:
                    self.combat_log.append(f"({nombre_limpio} se quedó sin Maná, ataca normal)")
                    
                    # 1. Fallback a ataque básico (Gasta AP y recupera Maná)
                    enemigo.ap -= 1
                    enemigo.mana = min(enemigo.mana_max, enemigo.mana + 15)
                    t_real = next((u for u in self.unidades if u.x == obj_x and u.y == obj_y), None)
                    
                    if t_real:
                        # 2. Empaquetamos el ataque básico
                        paquete = {'tipo': 'ataque_basico', 'atacante': enemigo, 'objetivo': t_real}
                        anim_base = getattr(enemigo, 'animacion_base', 'embestida')
                        sfx_1 = "sfx_brinco" if anim_base == "brinco" else None
                        sfx_2 = "sfx_ataque" if anim_base == "embestida" else "sfx_magia"
                        
                        enemigo.activar_animacion_visual(anim_base, obj_x, obj_y, sfx_inicio=sfx_1, sfx_impacto=sfx_2, paquete=paquete)
            else:
                # 1. Ataque físico normal planeado
                enemigo.ap -= 1
                enemigo.mana = min(enemigo.mana_max, enemigo.mana + 15)
                t_real = next((u for u in self.unidades if u.x == obj_x and u.y == obj_y), None)
                
                if t_real:
                    # 2. Empaquetamos el ataque básico
                    paquete = {'tipo': 'ataque_basico', 'atacante': enemigo, 'objetivo': t_real}
                    anim_base = getattr(enemigo, 'animacion_base', 'embestida')
                    sfx_1 = "sfx_brinco" if anim_base == "brinco" else None
                    sfx_2 = "sfx_ataque" if anim_base == "embestida" else "sfx_magia"
                    
                    enemigo.activar_animacion_visual(anim_base, obj_x, obj_y, sfx_inicio=sfx_1, sfx_impacto=sfx_2, paquete=paquete)

        # 5. CONGELAMOS EL JUEGO HASTA QUE EL ENEMIGO TERMINE SU ANIMACIÓN
        self.estado = "ANIMANDO"
        
        # (Nota: Asegúrate de borrar la línea que decía self.espera_ia = 30 que estaba aquí abajo,
        # ya no la necesitamos porque el candado de animación se encarga de todo de forma perfecta).
        self.espera_ia = 25

    def aplicar_resolucion(self, modo):
        global ANCHO, ALTO, OFFSET_X, OFFSET_Y, BALDOSA_W, BALDOSA_H
        
        # Obtenemos el tamaño real del monitor del usuario una sola vez
        monitor_w, monitor_h = pygame.display.get_desktop_sizes()[0]
        
        if modo == "VENTANA":
            # Usamos un tamaño fijo o proporcional al monitor para evitar el encogimiento
            n_w, n_h = 1100, 750 
            flags = pygame.RESIZABLE
            #os.environ['SDL_VIDEO_CENTERED'] = '1'
            ANCHO, ALTO = 1100, 750
        else: # FULLSCREEN
            n_w, n_h = monitor_w, monitor_h
            flags = pygame.NOFRAME
            os.environ['SDL_VIDEO_CENTERED'] = '1'
            #self.pantalla = pygame.display.set_mode((n_w, n_h), flags)
            ANCHO, ALTO = pygame.display.get_desktop_sizes()[0]

        # 1. Aplicar el cambio físico
        self.pantalla = pygame.display.set_mode((n_w, n_h), flags)
        #ANCHO, ALTO = pygame.display.get_desktop_sizes()[0]
        
        # 2. CALCULAR ESCALA (Basada en el alto original de 750)
        # Si la nueva pantalla es de 1500px de alto, escala será 2.0
        escala = ALTO / 750 
        
        # 3. ACTUALIZAR TAMAÑO DE BALDOSAS
        # Las baldosas base son 64x32. Las multiplicamos por la escala.
        BALDOSA_W = int(64 * escala)
        BALDOSA_H = int(32 * escala)
        
        # 4. RECALCULAR OFFSETS
        OFFSET_X = ANCHO // 2
        OFFSET_Y = ALTO // 5 # El mapa baja o sube proporcionalmente
        
        self.btn_v_ventana.center = (ANCHO // 2, ALTO * 0.27)
        self.btn_v_completa.center = (ANCHO // 2, ALTO * 0.38)
        self.btn_atras.center = (ANCHO // 2, ALTO * 0.54)
        # 5. REFRESCAR POSICIÓN DE UNIDADES
        # Muy importante: al cambiar el tamaño de baldosa, 
        # la posición visual (px, py) de todos cambia radicalmente.
        for u in self.unidades:
            u.px, u.py = proyectar(u.x, u.y)

    def conectar_ia(self):
        """Conecta con Gemini solo cuando se solicita, evitando trabar el menú."""
        if hasattr(self, 'cadena_ia'): 
            return # Si ya está conectada por una partida anterior, no hace nada
        if self.usar_llm:
            print("Módulo LLM Táctico: CONECTANDO...")
            from langchain_google_genai import ChatGoogleGenerativeAI
            from langchain_core.prompts import PromptTemplate
            from langchain_core.output_parsers import JsonOutputParser
            # Inicializamos Gemini rápido (Flash es ideal para no trabar los frames del juego)
            modelo_llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.2)
            
            # El parser mágico que obliga a la IA a respetar la estructura
            self.parser_llm = JsonOutputParser()
            
            # Pre-compilamos el prompt usando la estructura de LangChain
            plantilla_prompt = """
            Eres la IA táctica controlando al enemigo activo en un juego isométrico.
            
            En el contexto JSON encontrarás el campo "estrategia_asignada". DEBES seguir esta doctrina al elegir a tu objetivo:
            - JEFE FINAL (Si tu nombre es "El Soberano"): Eres la máxima amenaza. Tu prioridad absoluta es usar ataques de Área (AoE) si puedes golpear a 3 o más enemigos simultáneamente. Si no puedes usar AoE, persigue implacablemente al héroe con el HP más bajo en todo el tablero. Intercala tus ataques de daño con tus habilidades de "debuff", ignorando a los Tanques.
            - IMPLACABLE: Eres un general de élite y un asesino oportunista. Prioriza eliminar a "Sanadora", "Hechicera" o rematar enemigos con HP < 40%. 
              ¡APLICA VISIÓN PERIFÉRICA!: Antes de elegir un objetivo, calcula si la distancia hacia él es menor o igual a tu (movimiento + rango de tu mejor ataque). Si tu objetivo prioritario está más lejos que eso, o si tiene un "escudo", IGNÓRALO por este turno y ataca al objetivo sin escudo que tengas más cerca. 
              REGLA ANTI-ESCUDO: Los escudos bloquean 100% del daño. NUNCA gastes habilidades especiales ni maná en un objetivo con "escudo". Si obligatoriamente debes pegarle a alguien con escudo, tu acción DEBE ser "atacar" (ataque básico) para romperlo.
            - ESTÁNDAR: Juega normal. Ataca a los aliados más cercanos o a los que representen amenaza.
            - TORPE: Eres irracional. Ataca SIEMPRE al objetivo más cercano sin importar su clase o estados.

            Reglas del motor:
            1. Tienes 2 Puntos de Acción. Debes planear EXACTAMENTE 2 acciones consecutivas en un arreglo. Nadie actuará entre esas 2 acciones.
            2. No decides tu movimiento paso a paso, solo decides tu OBJETIVO FINAL.
            3. "objetivo" deben ser las coordenadas [x, y] de la casilla elegida.
            4. REGLA DE MAGIA: Si usas "cura", tu objetivo DEBE ser una unidad de "tropa_enemiga" que tenga HERIDAS (hp < hp_max). Si usas un "buff" (ej. escudo), aplícaselo a alguien de "tropa_enemiga" que NO tenga ese estado todavía. Si es un "ataque" o "debuff", elige a los "aliados_jugador".
            5. REGLA DE ACCIÓN: Puedes elegir entre Moverte ("accion": "moverse"), un Ataque Básico ("accion": "atacar", no gasta maná, recupera maná) o una Habilidad ("accion": "habilidad", "habilidad_idx": numero).
            6. PARA LA PRIMERA ACCIÓN: Compara la "distancia_a_ti" del objetivo con tu rango. Si la distancia es mayor a tu rango, elige "moverse" apuntando a las coordenadas [x, y] del objetivo. Si estás a rango, elige "atacar" o "habilidad" apuntando a sus coordenadas [x, y].
            7. PARA LA SEGUNDA ACCIÓN: Asume que tu primera acción fue un éxito. Elige "atacar" o "habilidad" apuntando a las MISMAS coordenadas [x, y] de tu objetivo de la primera acción.
            {format_instructions}
            
            Devuelve ÚNICAMENTE un JSON con esta estructura exacta (reemplaza los valores según tu decisión):
            {{
                "plan": [
                    {{"objetivo": [4, 5], "accion": "moverse", "habilidad_idx": null}},
                    {{"objetivo": [4, 5], "accion": "habilidad", "habilidad_idx": 0}}
                ]
            }}
            
            Contexto actual del turno: 
            {contexto}
            """
            
            prompt = PromptTemplate(
                template=plantilla_prompt,
                input_variables=["contexto"],
                partial_variables={"format_instructions": self.parser_llm.get_format_instructions()}
            )
            
            # Unimos todo en una cadena ejecutable
            self.cadena_ia = prompt | modelo_llm | self.parser_llm
            print("Módulo LLM Táctico: LISTO")
        else:
            print("Módulo LLM Táctico: APAGADO (Usando IA de respaldo)")

    def generar_terreno_organico(self, radio_ext=18):
        """Genera parches orgánicos usando las texturas del bioma actual."""
        mapa_temp = {}
        
        # Extraemos las texturas del bioma actual
        pasto = self.bioma["pasto"]
        tierra = self.bioma["tierra"]
        
        # PASO 1: Ruido Blanco (Usando las texturas dinámicas)
        for y in range(-radio_ext, CELDAS + radio_ext):
            for x in range(-radio_ext, CELDAS + radio_ext):
                mapa_temp[(x, y)] = tierra if random.random() < 0.45 else pasto

        # PASO 2: Suavizado Celular
        for _ in range(4):
            nuevo_mapa = {}
            for y in range(-radio_ext, CELDAS + radio_ext):
                for x in range(-radio_ext, CELDAS + radio_ext):
                    
                    vecinos_tierra = 0
                    for dy in [-1, 0, 1]:
                        for dx in [-1, 0, 1]:
                            if dx == 0 and dy == 0: continue
                            
                            textura_vecino = mapa_temp.get((x + dx, y + dy), pasto)
                            if textura_vecino == tierra:
                                vecinos_tierra += 1
                    
                    # REGLAS DE CONQUISTA
                    if vecinos_tierra > 4: nuevo_mapa[(x, y)] = tierra
                    elif vecinos_tierra < 4: nuevo_mapa[(x, y)] = pasto
                    else: nuevo_mapa[(x, y)] = mapa_temp[(x, y)]
                        
            mapa_temp = nuevo_mapa
            
        return mapa_temp
    
    def es_mapa_valido(self):
        """Verifica que ninguna casilla jugable haya quedado encerrada por obstáculos."""
        casillas_vacias = set()
        
        # 1. Contamos todas las casillas del 15x15 que NO tienen obstáculos
        for y in range(CELDAS):
            for x in range(CELDAS):
                if (x, y) not in self.obstaculos:
                    casillas_vacias.add((x, y))
                    
        if not casillas_vacias: 
            return True
            
        # 2. Tomamos la primera casilla vacía que encontremos para derramar el "agua"
        inicio = next(iter(casillas_vacias))
        visitadas = set([inicio])
        cola = [inicio]
        
        # 3. El agua se expande (Algoritmo BFS)
        while cola:
            ax, ay = cola.pop(0)
            
            # Revisamos los 4 vecinos (Norte, Sur, Este, Oeste)
            for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
                nx, ny = ax + dx, ay + dy
                
                # Si el vecino está dentro del tablero, está vacío y no ha sido visitado...
                if 0 <= nx < CELDAS and 0 <= ny < CELDAS:
                    if (nx, ny) in casillas_vacias and (nx, ny) not in visitadas:
                        visitadas.add((nx, ny))
                        cola.append((nx, ny))
                        
        # 4. El seguro: Si el agua logró tocar TODAS las casillas vacías, el mapa no tiene encierros
        return len(visitadas) == len(casillas_vacias)
    
    def iniciar_cinematica(self, usar_llm):
        """Prepara el reproductor de la historia antes de empezar la partida."""
        self.usa_ia_llm = usar_llm
        self.estado = "CINEMATICA"
        self.cine_indice = 1
        self.cine_alpha = 0.0
        self.cine_fase = "FADE_IN"
        self.cine_timer = 0
        
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.fadeout(1500)
            
        # >>> NUEVO: SONIDO PARA LA PRIMERA IMAGEN <<<
        #self.reproducir_sfx("sfx_click_menu") 
        # (Nota: Puedes cambiar "sfx_click_menu" por otro asset si agregas un sonido nuevo como "sfx_pagina")

    def dibujar_cinematica(self):
        """Renderiza las imágenes a pantalla completa con efecto de fundido."""
        self.pantalla.fill(NEGRO)
        
        # Si ya pasamos la imagen 3, iniciamos el juego real
        if self.cine_indice > 3:
            self.iniciar_partida()
            return

        clave_img = f"intro_{self.cine_indice}"
        img_orig = self.assets_originales.get(clave_img)
        
        if img_orig:
            # Estiramos la imagen al tamaño de la ventana
            img_escala = pygame.transform.smoothscale(img_orig, (ANCHO, ALTO))
            img_escala.set_alpha(int(self.cine_alpha))
            self.pantalla.blit(img_escala, (0, 0))
        else:
            # Seguro anti-crasheos por si falta una imagen
            self.cine_fase = "FADE_OUT"
            self.cine_alpha = 0

        # Máquina de estados del fundido
        if self.cine_fase == "FADE_IN":
            self.cine_alpha += 4 # Velocidad de aparición
            if self.cine_alpha >= 255:
                self.cine_alpha = 255
                self.cine_fase = "MOSTRAR"
                self.cine_timer = 180 # 3 segundos en pantalla (a 60 FPS)
                
        elif self.cine_fase == "MOSTRAR":
            self.cine_timer -= 1
            if self.cine_timer <= 0:
                self.cine_fase = "FADE_OUT"
                
        elif self.cine_fase == "FADE_OUT":
            self.cine_alpha -= 5 # Velocidad de desaparición
            if self.cine_alpha <= 0:
                self.cine_alpha = 0
                self.cine_indice += 1
                self.cine_fase = "FADE_IN"
                
                # >>> NUEVO: SONIDO PARA LAS SIGUIENTES IMÁGENES <<<
                # Solo hacemos que suene si la imagen que sigue es parte de la historia (1, 2 o 3)
                # Así evitamos que suene cuando va a cargar el tablero real.
                if self.cine_indice <= 3:
                    self.reproducir_sfx("sfx_papel")
                
        # Aviso sutil para que el jugador sepa que puede omitirlo
        txt_saltar = self.fuente.render("Presiona ESPACIO o HAZ CLIC para saltar", True, (150, 150, 150))
        self.pantalla.blit(txt_saltar, (ANCHO - txt_saltar.get_width() - 20, ALTO - 30))

    def iniciar_partida(self):
        """La carga técnica real del tablero una vez terminada la historia."""
        self.pantalla.fill(NEGRO)
        txt_carga = self.fuente_tit.render("PREPARANDO BATALLA...", True, AMARILLO)
        self.pantalla.blit(txt_carga, (ANCHO//2 - txt_carga.get_width()//2, ALTO//2))
        pygame.display.flip() 
        
        self.unidades.clear()
        self.ronda_actual = 1
        
        if getattr(self, 'usa_ia_llm', False):
            self.conectar_ia()
            
        self.cambiar_musica("tema_batalla.ogg")
        self.generar_nivel()

    def generar_nivel(self):
        """Genera muros, reposiciona a los aliados vivos y crea enemigos escalados."""
        self.obstaculos.clear()
        self.decoraciones_obs = {} # >>> NUEVO: Guarda qué textura tiene cada obstáculo
        self.es_tutorial = False
        # =========================================================
        # >>> GESTOR DE BIOMAS (FASES) <<<
        # =========================================================
        # Define los nombres de las claves que pusiste en cargar_todos_los_assets
        biomas = {
            1: {"pasto": "pastof1", "tierra": "tierraf1", "arbol": "arbolf1", "roca": "rocaf1"},
            2: {"pasto": "pastof2", "tierra": "tierraf2", "arbol": "arbolf2", "roca": "rocaf2"},
            3: {"pasto": "pastof3", "tierra": "tierraf3", "arbol": "arbolf3", "roca": "rocaf3"},
            4: {"pasto": "pastof4", "tierra": "tierraf4", "arbol": "arbolf4", "roca": "rocaf4"},
            5: {"pasto": "pastof5", "tierra": "tierraf5", "arbol": "arbolf5", "roca": "rocaf5"},
        }
        
        # Seleccionamos la fase (Ej: si estás en ronda 5, usará la fase 4)
        clave_fase = 1
        if self.ronda_actual == 2: clave_fase = 2
        if self.ronda_actual == 3: clave_fase = 3
        if self.ronda_actual == 4: clave_fase = 4
        if self.ronda_actual == 5: clave_fase = 5

        self.bioma = biomas[clave_fase]
        
        # Generamos el suelo usando el bioma elegido
        self.mapa_texturas = self.generar_terreno_organico(radio_ext=18)
        
        self.combat_log.clear()
        self.combat_log.append(f"¡Comienza la Ronda {self.ronda_actual}!")
        self.log_scroll_offset = 0
        self.unidades = [u for u in self.unidades if u.equipo == 'aliado']

        # =========================================================
        # >>> 1. MUROS INTERNOS (REGLA: MÁXIMO 2 PEGADOS) <<<
        # =========================================================
        while True:
            self.obstaculos.clear()
            self.decoraciones_obs.clear()
            
            exitos = 0
            intentos = 0
            meta_obstaculos = random.randint(12, 16)
            
            # El límite de intentos evita que el bucle se quede infinito si el mapa se llena
            while exitos < meta_obstaculos and intentos < 200:
                intentos += 1
                rx, ry = random.randint(1, 13), random.randint(1, 13)
                if (rx, ry) in self.obstaculos: continue
                
                # REVISAMOS VECINOS EXISTENTES (En las 8 direcciones)
                vecinos = []
                for dy in [-1, 0, 1]:
                    for dx in [-1, 0, 1]:
                        if dx == 0 and dy == 0: continue
                        if (rx + dx, ry + dy) in self.obstaculos:
                            vecinos.append((rx + dx, ry + dy))
                            
                # Regla 1: Si tocaría a 2 o más bloques, formaría un grupo de 3. -> RECHAZADO
                if len(vecinos) > 1: continue
                
                # Regla 2: Si toca a 1 bloque, ese bloque vecino debe estar completamente solo.
                es_valido = True
                if len(vecinos) == 1:
                    vx, vy = vecinos[0]
                    # Contamos los vecinos del vecino
                    vecinos_del_vecino = sum(1 for ddy in [-1,0,1] for ddx in [-1,0,1] 
                                             if (ddx!=0 or ddy!=0) and (vx+ddx, vy+ddy) in self.obstaculos)
                    
                    if vecinos_del_vecino > 0: 
                        es_valido = False # El vecino ya tenía pareja, formaría grupo de 3 -> RECHAZADO
                        
                if es_valido:
                    self.obstaculos.add((rx, ry))
                    exitos += 1
                    # Opcional: Si quieres que los obstáculos internos también sean rocas/árboles
                    # quita el '#' de la siguiente línea:
                    self.decoraciones_obs[(rx, ry)] = random.choices(
                        [self.bioma["arbol"], self.bioma["roca"]], 
                        weights=[60, 40], 
                        k=1
                    )[0]
                    
            # Comprobamos con tu Algoritmo de Agua que no haya encerrado a nadie
            if self.es_mapa_valido():
                break 

        # =========================================================
        # >>> 2. OBSTÁCULOS EXTERIORES (EL BOSQUE DINÁMICO) <<<
        # =========================================================
        radio_ext = 18
        for y in range(-radio_ext, CELDAS + radio_ext):
            for x in range(-radio_ext, CELDAS + radio_ext):
                if x < 0 or x >= CELDAS or y < 0 or y >= CELDAS:
                    if random.random() < 0.07:
                        
                        tiene_vecino = False
                        for dy in [-1, 0, 1]:
                            for dx in [-1, 0, 1]:
                                if (x + dx, y + dy) in self.obstaculos:
                                    tiene_vecino = True; break
                            if tiene_vecino: break
                            
                        if not tiene_vecino:
                            self.obstaculos.add((x, y))
                            # Le asignamos la textura del bioma correspondiente!
                            self.decoraciones_obs[(x, y)] = random.choices(
                                [self.bioma["arbol"], self.bioma["roca"]], 
                                weights=[70, 30], 
                                k=1
                            )[0]

        def buscar_sitio_vacio(rango_x, rango_y):
            intentos = 0
            while intentos < 50:
                rx, ry = random.randint(rango_x[0], rango_x[1]), random.randint(rango_y[0], rango_y[1])
                if (rx, ry) not in self.obstaculos and not any(u.x == rx and u.y == ry for u in self.unidades):
                    return rx, ry
                intentos += 1
            return None 

        # 2. CREACIÓN INICIAL (Solo ocurre al empezar la campaña en la Ronda 1)
        if self.ronda_actual == 1:
            clases_para_jugador = ["Héroe", "Soporte", "Hechicera", "Sanadora", "Tanque"] 
            for nombre_clase in clases_para_jugador:
                plantilla = CLASES_UNIDADES[nombre_clase]
                # Los instanciamos temporalmente en (0,0), luego los moveremos a su posición real
                nueva_u = Unidad(0, 0, 'aliado', plantilla, plantilla, nombre_clase)
                self.unidades.append(nueva_u)
                
            # Configurar HUD y turnos por primera vez
            aliados_actuales = [u for u in self.unidades if u.equipo == 'aliado']
            aliados_actuales.sort(key=lambda x: x.vel, reverse=True) 
            self.orden_fijo_hud = aliados_actuales
            self.total_aliados_inicio = len(aliados_actuales)

        # 3. REPOSICIONAMIENTO TÁCTICO (Ocurre en TODAS las rondas para los supervivientes)
        for aliado in [u for u in self.unidades if u.equipo == 'aliado']:
            # El Tanque se despliega más adelantado y centrado (Vanguardia)
            if aliado.nombre == "Tanque":
                pos = buscar_sitio_vacio((4, 6), (4, 6))
            elif aliado.nombre == "Héroe":
                pos = buscar_sitio_vacio((2, 4), (2, 4))
            # Los demás se quedan en la zona segura (Retaguardia)
            else:
                pos = buscar_sitio_vacio((0, 4), (0, 4))
                
            if pos:
                # Actualizamos su coordenada lógica en el tablero
                aliado.x, aliado.y = pos[0], pos[1]
                aliado.direccion = "so"
                # --- NOTA TÉCNICA IMPORTANTE ---
                # Si tu clase 'Unidad' tiene un método para recalcular su posición 
                # en píxeles (px, py) a partir de X e Y para el dibujo isométrico, 
                # debes llamarlo aquí. Por ejemplo:
                # aliado.actualizar_coordenadas_isometricas() 
                # (Si lo haces en el bucle principal frame a frame, no te preocupes).

        # 4. Generar Enemigos (Igual que antes)
        if self.ronda_actual == 5:
            self.cambiar_musica("tema_jefe.ogg")
            plantilla_jefe = {
                "hp": 900, "mana": 100, "atk": 55, "mag": 55, "vel": 110, "rng": 1, "mov": 4,
                
                # >>> NUEVO: Animación para su ataque normal y escala para que se vea gigante
                "animacion_base": "embestida", 
                "escala_visual": 1.3, 
                
                "skills": [
                    # 1. Daño mágico masivo en área 
                    {"nombre": "Aniquilación", "costo": 2, "costo_mana": 80, "tipo": "aoe", "rng": 8, "rng_aoe": 3, "usa_magia": True, "escalado": 3,
                     "animacion": "brinco", "sfx_impacto": "sfx_magia", "sfx_detonacion": "sfx_magia", "turnos_preparacion": 1},
                    
                    # 2. Ataque físico a un solo objetivo 
                    {"nombre": "Tajo Infernal", "costo": 1, "costo_mana": 35, "tipo": "ataque", "rng": 1, "usa_magia": False, "escalado": 2.5,
                     "animacion": "embestida", "sfx_impacto": "sfx_ataque"},
                    
                    # 3. Debuff poderoso 
                    {"nombre": "Mirada del Terror", "costo": 1, "costo_mana": 40, "tipo": "debuff", "subtipo": "bajar_atk", "duracion": 1, "escalado": 0.4, "rng": 4, "rng_aoe": 5, "usa_magia": True,
                     "animacion": "brinco", "sfx_impacto": "sfx_debuffo"},
                    
                    # 4. Defensa (Se pone un Escudo Divino a sí mismo sin gastar turno de movimiento gracias al auto-casteo)
                    {"nombre": "Cura Vil", "costo": 1, "costo_mana": 30, "tipo": "cura", "rng": 3, "usa_magia": True, "escalado": 1.5,
                    "animacion": "brinco","sfx_impacto": "sfx_buffo"}
                ]
            }
            pos_jefe = buscar_sitio_vacio((8, 12), (8, 12))
            if pos_jefe:
                jefe = Unidad(pos_jefe[0], pos_jefe[1], 'enemigo', plantilla_jefe, plantilla_jefe, "Soberano")
                self.unidades.append(jefe)
                
        else:
            # =========================================================
            # >>> SISTEMA DE PRESUPUESTO DEL DIRECTOR (IA DE OLEADAS) <<<
            # =========================================================
            
            # 1. Definimos cuánto "cuesta" comprar cada enemigo
            costos_enemigos = {
                "Lacayo": 5,
                "Troll": 15,
                "Acechador": 10,
                "Cultista": 10,
                "Ogro": 30
            }
            
            # 2. Asignamos el presupuesto del turno
            # Ronda 1 = 18 pts (Puede comprar 3 peones, o 1 Ogro y 1 peon. ¡Nunca un Élite!)
            # Ronda 2 = 26 pts (Puede comprar 1 Élite, o 2 Ogros, o 5 Peones)
            # Ronda 6 = 58 pts (Puede comprar 2 Élites y 1 Peon)
            presupuesto = 20 + (self.ronda_actual * 5) 
            
            # Límite de "espacio" en el tablero para no llenarlo de 15 Peones
            max_enemigos_pantalla = min(5 + (self.ronda_actual // 2), 9)
            enemigos_comprados = 0
            
            mult_enemigo = self.ronda_actual - 1 

            # 3. El juego va "de compras" mientras tenga dinero y espacio
            while presupuesto >= min(costos_enemigos.values()) and enemigos_comprados < max_enemigos_pantalla:
                
                # Filtramos el catálogo: ¿Cuáles enemigos nos alcanza para comprar?
                comprables = [tipo for tipo, costo in costos_enemigos.items() if costo <= presupuesto]
                
                if not comprables:
                    break # Si no nos alcanza para ninguno, cerramos la tienda
                    
                # Elegimos uno al azar de los que sí podemos pagar
                tipo = random.choice(comprables)
                
                # Pagamos el costo del enemigo restándolo del presupuesto
                presupuesto -= costos_enemigos[tipo]
                
                # 4. Lo colocamos en el tablero
                pos_e = buscar_sitio_vacio((9, 14), (9, 14))
                if pos_e:
                    plantilla_base = CLASES_UNIDADES[tipo].copy() 
                    
                    # Conservamos tu escalado de estadísticas (Un Peón de ronda 4 pega más fuerte que uno de ronda 1)
                    plantilla_base["hp"] += (10 * mult_enemigo)
                    plantilla_base["atk"] += (3 * mult_enemigo)
                    plantilla_base["mag"] += (3 * mult_enemigo)
                    
                    nombre_nivel = f"{tipo}"
                    nueva_e = Unidad(pos_e[0], pos_e[1], 'enemigo', plantilla_base, plantilla_base, nombre_nivel)
                    nueva_e.hp = plantilla_base["hp"] 
                    nueva_e.max_hp = plantilla_base["hp"]
                    self.unidades.append(nueva_e)
                    
                    enemigos_comprados += 1

        self.estado = "CALCULAR_TURNO"
        self.suelo_dificultad = 0
        self.total_enemigos_inicio = len([u for u in self.unidades if u.equipo == 'enemigo'])
        for u in self.unidades:
            # Reseteamos el reloj de todos como si fuera el primer turno de la partida.
            # El que tenga mayor velocidad (ej: 125), obtendrá un AV menor (ej: 80) y atacará primero.
            u.av_actual = 10000 / u.vel

    def generar_tutorial(self):
        """Prepara un escenario controlado 1v1 para enseñar a jugar."""
        self.es_tutorial = True
        self.ronda_actual = 1
        self.unidades.clear()
        self.obstaculos.clear()
        self.decoraciones_obs = {}
        self.zonas_peligro = []
        
        # Usamos el pasto normal de la Fase 1
        self.bioma = {"pasto": "pastof1", "tierra": "tierraf1", "arbol": "arbolf1", "roca": "rocaf1"}
        self.mapa_texturas = self.generar_terreno_organico(radio_ext=18)
        
        # 1. Crear a nuestro Héroe de prueba
        plantilla_h = CLASES_UNIDADES["Héroe"]
        heroe = Unidad(7, 12, 'aliado', plantilla_h, plantilla_h, "Héroe")
        self.unidades.append(heroe)
        
        # 2. Crear al Enemigo de práctica (Inofensivo)
        plantilla_e = CLASES_UNIDADES["Ogro"]
        lacayo = Unidad(7, 4, 'enemigo', plantilla_e, plantilla_e, "Ogro")
        lacayo.atk = 1 # Para que no te mate si te equivocas
        self.unidades.append(lacayo)

        heroe.mirar_hacia(lacayo.x, lacayo.y)
        lacayo.mirar_hacia(heroe.x, heroe.y)

        self.orden_fijo_hud = [heroe]
        self.total_aliados_inicio = 1
        self.combat_log.clear()
        self.combat_log.append("¡Bienvenido al entrenamiento táctico!")
        
        # 3. Textos del cuadro de diálogo
        self.tutorial_paso = 0
        self.tutorial_textos = [
            "¡BIENVENIDO A THE CORRUPTED FOREST!\nTe enseñaremos lo básico para sobrevivir en el bosque.",
            "LA INTERFAZ (HUD):\nEn la pantalla encontrarás 5 elementos principales que te\nayudarán a controlar el campo de batalla:",
            "ELEMENTOS DEL HUD:\n1. Mapa Táctico  2. Historial  3. Tarjetas de Aliados\n4. Línea de Tiempo  5. Menú de Acciones",
            "MAPA TÁCTICO:\nUbicado en la parte superior derecha. Al hacer clic, despliega\nun mapa con las posiciones de todas las unidades y obstáculos.",
            "HISTORIAL DE COMBATE:\nUbicado en la parte inferior izquierda. Al hacer clic, despliega\nun registro detallado de todas las acciones de la batalla.",
            "TARJETAS DE ALIADOS:\nSe encuentran en la parte inferior de la pantalla. Al hacer clic\nsobre ellas, se desplegarán los detalles de tu unidad.",
            "DETALLES DE UNIDADES:\nEn la pantalla de detalles de cada personaje podrás revisar\ntodas sus estadísticas, habilidades y estados alterados.",
            "DETALLES DE ENEMIGOS:\nPara inspeccionar a un enemigo y ver sus estadísticas, solo\ndebes hacer clic en la casilla donde está parado.",
            "LÍNEA DE TIEMPO:\nSe encuentra en la parte superior izquierda de la pantalla y\nmuestra el orden de los próximos turnos.",
            "LÍNEA DE TIEMPO:\nMientras mayor sea la 'VELOCIDAD' de una unidad, más rápido\nvolverá a ser su turno para actuar.",
            "LÍNEA DE TIEMPO:\nTambién puedes hacer clic en los retratos de esta línea\npara inspeccionar rápidamente a cualquier unidad.",
            "MENÚ DE ACCIONES:\nTienes 3 acciones principales. Cada una gasta 1 Punto de Acción:\n1. Moverse   2. Atacar   3. Habilidades",
            "EL MOVIMIENTO:\nHaz clic en tu personaje o usa el menú flotante.\nSelecciona '1. MOVERSE' y elige una casilla verde iluminada.",
            "EL MOVIMIENTO:\nMientras mayor sea tu estadística de 'MOVIMIENTO',\nmás casillas podrás avanzar por el tablero.",
            "EL ATAQUE FÍSICO:\nAcércate al enemigo y selecciona '2. ATACAR'.\nTu atributo 'RANGO' determina desde qué tan lejos golpeas.",
            "LAS HABILIDADES:\nCuestan Puntos de Maná (MP) y Puntos de Acción (AP).\nSelecciona '3. HABILIDADES' para ver tu arsenal.",
            "EL OBJETIVO:\nDestruye al Muñeco de Prueba usando tus ataques.\n¡Buena suerte, comandante!"
        ]
        
        self.estado = "CALCULAR_TURNO"
        self.suelo_dificultad = 0
        self.total_enemigos_inicio = 1
        for u in self.unidades:
            u.av_actual = 10000 / u.vel

    def dibujar_caja_tutorial(self):
        if not getattr(self, 'es_tutorial', False) or self.tutorial_paso >= len(self.tutorial_textos):
            return
            
        factor = ALTO / 750.0
        ancho_caja = int(600 * factor)
        alto_caja = int(140 * factor)
        cx = (ANCHO - ancho_caja) // 2
        cy = ALTO - alto_caja - int(550 * factor) # Flota justo encima del HUD del jugador
        
        rect_caja = pygame.Rect(cx, cy, ancho_caja, alto_caja)
        
        # 1. FONDO SPECIAL (Papel Oscuro)
        fondo_tut = self.obtener_textura_ui(ancho_caja, alto_caja, "ui_regular", radio=10, tinte_base=(160, 150, 140))
        self.pantalla.blit(fondo_tut, (cx, cy))
        pygame.draw.rect(self.pantalla, (110, 100, 90), rect_caja, 6, border_radius=10)
        
        # 2. BOTONES DE NAVEGACIÓN DINÁMICOS
        paso_actual = self.tutorial_paso
        total_pasos = len(self.tutorial_textos)
        
        btn_flecha_w, btn_flecha_h = int(50 * factor), int(35 * factor)
        btn_fin_w = int(130 * factor)
        
        # Reseteamos rectángulos para evitar "clics fantasma" si desaparecen
        self.btn_tut_izq = pygame.Rect(0,0,0,0)
        self.btn_tut_der = pygame.Rect(0,0,0,0)
        self.btn_tut_fin = pygame.Rect(0,0,0,0)
        
        mx, my = pygame.mouse.get_pos()
        f_btn = pygame.font.Font(self.ruta_fuente_bold, max(12, int(16 * factor)))
        
        # --- A) Flecha Izquierda (Anterior) ---
        # Solo aparece si NO estamos en el primer paso (paso 0)
        if paso_actual > 0:
            self.btn_tut_izq = pygame.Rect(cx + int(15*factor), cy + alto_caja - btn_flecha_h - int(7*factor), btn_flecha_w, btn_flecha_h)
            hover_i = self.btn_tut_izq.collidepoint((mx, my))
            if hover_i: self.cursor_pide_mano = True
            
            tex_i = self.obtener_textura_ui(btn_flecha_w, btn_flecha_h, "ui_regular", radio=5, hover=hover_i)
            self.pantalla.blit(tex_i, self.btn_tut_izq.topleft)
            pygame.draw.rect(self.pantalla, AMARILLO if hover_i else (150, 120, 80), self.btn_tut_izq, 2, border_radius=5)
            
            txt_i = f_btn.render("<", True, (40, 25, 15))
            self.pantalla.blit(txt_i, (self.btn_tut_izq.centerx - txt_i.get_width()//2, self.btn_tut_izq.centery - txt_i.get_height()//2))

        # --- B) Flecha Derecha (Siguiente) ---
        # Aparece siempre EXCEPTO en el último paso
        if paso_actual < total_pasos - 1:
            self.btn_tut_der = pygame.Rect(cx + ancho_caja - btn_flecha_w - int(15*factor), cy + alto_caja - btn_flecha_h - int(7*factor), btn_flecha_w, btn_flecha_h)
            hover_d = self.btn_tut_der.collidepoint((mx, my))
            if hover_d: self.cursor_pide_mano = True
            
            tex_d = self.obtener_textura_ui(btn_flecha_w, btn_flecha_h, "ui_regular", radio=5, hover=hover_d)
            self.pantalla.blit(tex_d, self.btn_tut_der.topleft)
            pygame.draw.rect(self.pantalla, AMARILLO if hover_d else (150, 120, 80), self.btn_tut_der, 2, border_radius=5)
            
            txt_d = f_btn.render(">", True, (40, 25, 15))
            self.pantalla.blit(txt_d, (self.btn_tut_der.centerx - txt_d.get_width()//2, self.btn_tut_der.centery - txt_d.get_height()//2))

        # --- C) Botón Entendido (Terminar) ---
        # Solo aparece EXACTAMENTE en el último paso
        elif paso_actual == total_pasos - 1:
            f_btn_fin = pygame.font.Font(self.ruta_fuente_bold, max(12, int(14 * factor))) # Letra un poco más chica para que quepa bien
            self.btn_tut_fin = pygame.Rect(cx + ancho_caja - btn_fin_w - int(15*factor), cy + alto_caja - btn_flecha_h - int(7*factor), btn_fin_w, btn_flecha_h)
            hover_f = self.btn_tut_fin.collidepoint((mx, my))
            if hover_f: self.cursor_pide_mano = True
            
            tex_f = self.obtener_textura_ui(btn_fin_w, btn_flecha_h, "ui_regular", radio=5, hover=hover_f)
            self.pantalla.blit(tex_f, self.btn_tut_fin.topleft)
            pygame.draw.rect(self.pantalla, AMARILLO if hover_f else (150, 120, 80), self.btn_tut_fin, 2, border_radius=5)
            
            txt_f = f_btn_fin.render("ENTENDIDO", True, (40, 25, 15))
            self.pantalla.blit(txt_f, (self.btn_tut_fin.centerx - txt_f.get_width()//2, self.btn_tut_fin.centery - txt_f.get_height()//2))

        # 3. Dibujar el texto línea por línea (El Título es Amarillo, lo demás Blanco)
        texto_actual = self.tutorial_textos[self.tutorial_paso]
        lineas = texto_actual.split('\n')
        f_tit = pygame.font.Font(self.ruta_fuente_bold, max(15, int(19 * factor)))
        f_norm = pygame.font.Font(self.ruta_fuente_reg, max(13, int(16 * factor)))
        
        for i, linea in enumerate(lineas):
            f_usar = f_tit if i == 0 else f_norm
            color_usar = AMARILLO if i == 0 else BLANCO
            txt = f_usar.render(linea, True, color_usar)
            self.pantalla.blit(txt, (cx + int(20 * factor), cy + int(15 * factor) + (i * int(28 * factor))))

    def dibujar_pantalla_inicial(self):
        # 1. FONDO OPTIMIZADO (A 60 FPS puros)
        self.pantalla.blit(self.obtener_fondo_menu(110), (0, 0))

        # TÍTULO CON SOMBRA
        titulo = self.fuente_tit.render("THE CORRUPTED FOREST", True, AMARILLO)
        sombra = self.fuente_tit.render("THE CORRUPTED FOREST", True, NEGRO)
        self.pantalla.blit(sombra, (ANCHO // 2 - titulo.get_width() // 2 + 3, 103)) 
        self.pantalla.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 100))

        mx, my = pygame.mouse.get_pos()

        # Áreas clickeables
        self.btn_jugar = pygame.Rect(ANCHO // 2 - 100, 250, 200, 50)
        self.btn_instrucciones = pygame.Rect(ANCHO // 2 - 100, 320, 200, 50)
        self.btn_config = pygame.Rect(ANCHO // 2 - 100, 390, 200, 50)
        self.btn_salir = pygame.Rect(ANCHO // 2 - 100, 460, 200, 50) 

        botones = [
            (self.btn_jugar, "JUGAR"),
            (self.btn_instrucciones, "CÓMO JUGAR"),
            (self.btn_config, "CONFIGURACIÓN"),
            (self.btn_salir, "SALIR")
        ]

        img_boton = self.assets_originales.get("textura_boton")

        for rect, texto in botones:
            hover = rect.collidepoint((mx, my))
            if hover: self.cursor_pide_mano = True

            # 1. Sombra exterior (Se dibujará limpia al fondo)
            pygame.draw.rect(self.pantalla, (15, 10, 5), (rect.x + 4, rect.y + 4, rect.w, rect.h), border_radius=10)

            # 2. Pegar la textura con "Recorte de Máscara"
            if img_boton:
                # A. Creamos una superficie transparente del tamaño exacto del botón
                surf_btn = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
                
                # B. Dibujamos una forma blanca redondeada (Esta será nuestro "cortador de galletas")
                pygame.draw.rect(surf_btn, (255, 255, 255, 255), surf_btn.get_rect(), border_radius=10)
                
                # C. Preparamos la textura de madera
                tex_btn = pygame.transform.scale(img_boton, (rect.width, rect.height))
                if hover: tex_btn.fill((40, 40, 0), special_flags=pygame.BLEND_RGB_ADD)
                else: tex_btn.fill((160, 160, 160), special_flags=pygame.BLEND_RGB_MULT)
                
                # D. BLEND_RGBA_MIN obliga a la madera a tomar las esquinas invisibles del "cortador"
                surf_btn.blit(tex_btn, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                
                # E. Pegamos el botón ya perfectamente redondeado en la pantalla
                self.pantalla.blit(surf_btn, rect.topleft)
            else:
                pygame.draw.rect(self.pantalla, (60, 40, 25), rect, border_radius=10)

            # 3. Borde cortador
            color_borde = AMARILLO if hover else (40, 25, 15)
            pygame.draw.rect(self.pantalla, color_borde, rect, 6, border_radius=10) # Grosor en 6

            # 4. Texto
            txt_color = BLANCO if hover else (220, 200, 180)
            txt_s = self.fuente.render(texto, True, (20, 10, 5))
            txt = self.fuente.render(texto, True, txt_color)
            
            self.pantalla.blit(txt_s, (rect.centerx - txt_s.get_width() // 2 + 2, rect.centery - txt_s.get_height() // 2 + 2))
            self.pantalla.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))

    def dibujar_menu_config(self):
        # 1. FONDO OPTIMIZADO (Oscurecido a 130)
        self.pantalla.blit(self.obtener_fondo_menu(130), (0, 0))
        subtitulo = self.fuente.render("AJUSTES", True, BLANCO)
        self.pantalla.blit(subtitulo, (ANCHO // 2 - subtitulo.get_width() // 2, 80))
        mx, my = pygame.mouse.get_pos()

        # Botones base compartidos
        btn_opc1 = pygame.Rect(ANCHO // 2 - 150, ALTO * 0.3, 300, 50)
        btn_opc2 = pygame.Rect(ANCHO // 2 - 150, ALTO * 0.4, 300, 50)
        btn_volver = pygame.Rect(ANCHO // 2 - 150, ALTO * 0.6, 300, 50)

        botones = []

        if self.estado == "CONFIGURACIONES":
            self.btn_pantalla = btn_opc1
            self.btn_audio = btn_opc2
            self.btn_atras = btn_volver
            botones = [(self.btn_pantalla, "PANTALLA"), (self.btn_audio, "AUDIO"), (self.btn_atras, "VOLVER")]
            
        elif self.estado == "CONFIG_PANTALLA":
            self.btn_v_ventana = btn_opc1
            self.btn_v_completa = btn_opc2
            self.btn_atras = btn_volver
            botones = [(self.btn_v_ventana, "MODO VENTANA"), (self.btn_v_completa, "PANTALLA COMPLETA"), (self.btn_atras, "VOLVER")]
            
        elif self.estado == "CONFIG_AUDIO":
            self.btn_atras = btn_volver
            botones = [(self.btn_atras, "VOLVER")]
            
            # --- BARRAS DE AUDIO ---
            self.rect_barra_musica = pygame.Rect(ANCHO//2 - 150, ALTO * 0.35, 300, 20)
            self.rect_barra_sfx = pygame.Rect(ANCHO//2 - 150, ALTO * 0.48, 300, 20)
            
            self.pantalla.blit(self.fuente.render(f"MÚSICA: {int(self.volumen_musica*100)}%", True, BLANCO), (ANCHO//2 - 150, ALTO * 0.35 - 25))
            self.pantalla.blit(self.fuente.render(f"EFECTOS: {int(self.volumen_sfx*100)}%", True, BLANCO), (ANCHO//2 - 150, ALTO * 0.48 - 25))
            
            pygame.draw.rect(self.pantalla, (20, 20, 25), self.rect_barra_musica, border_radius=10)
            pygame.draw.rect(self.pantalla, (100, 255, 100), (self.rect_barra_musica.x, self.rect_barra_musica.y, int(300 * self.volumen_musica), 20), border_radius=10)
            
            pygame.draw.rect(self.pantalla, (20, 20, 25), self.rect_barra_sfx, border_radius=10)
            pygame.draw.rect(self.pantalla, (100, 255, 100), (self.rect_barra_sfx.x, self.rect_barra_sfx.y, int(300 * self.volumen_sfx), 20), border_radius=10)
            
            if self.rect_barra_musica.collidepoint((mx, my)) or self.rect_barra_sfx.collidepoint((mx, my)):
                self.cursor_pide_mano = True

        # Dibujado dinámico de los botones asignados
        img_boton = self.assets_originales.get("textura_boton")

        # Dibujado dinámico de los botones asignados
        for rect, texto in botones:
            hover = rect.collidepoint((mx, my))
            if hover: self.cursor_pide_mano = True

            # 1. Sombra exterior (Se dibujará limpia al fondo)
            pygame.draw.rect(self.pantalla, (15, 10, 5), (rect.x + 4, rect.y + 4, rect.w, rect.h), border_radius=10)

            # 2. Pegar la textura con "Recorte de Máscara"
            if img_boton:
                # A. Creamos una superficie transparente del tamaño exacto del botón
                surf_btn = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
                
                # B. Dibujamos una forma blanca redondeada (Esta será nuestro "cortador de galletas")
                pygame.draw.rect(surf_btn, (255, 255, 255, 255), surf_btn.get_rect(), border_radius=10)
                
                # C. Preparamos la textura de madera
                tex_btn = pygame.transform.scale(img_boton, (rect.width, rect.height))
                if hover: tex_btn.fill((40, 40, 0), special_flags=pygame.BLEND_RGB_ADD)
                else: tex_btn.fill((160, 160, 160), special_flags=pygame.BLEND_RGB_MULT)
                
                # D. BLEND_RGBA_MIN obliga a la madera a tomar las esquinas invisibles del "cortador"
                surf_btn.blit(tex_btn, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                
                # E. Pegamos el botón ya perfectamente redondeado en la pantalla
                self.pantalla.blit(surf_btn, rect.topleft)
            else:
                pygame.draw.rect(self.pantalla, (60, 40, 25), rect, border_radius=10)

            # 3. Borde cortador
            color_borde = AMARILLO if hover else (40, 25, 15)
            pygame.draw.rect(self.pantalla, color_borde, rect, 6, border_radius=10) # Grosor en 6

            # 4. Texto
            txt_color = BLANCO if hover else (220, 200, 180)
            txt_s = self.fuente.render(texto, True, (20, 10, 5))
            txt = self.fuente.render(texto, True, txt_color)
            
            self.pantalla.blit(txt_s, (rect.centerx - txt_s.get_width() // 2 + 2, rect.centery - txt_s.get_height() // 2 + 2))
            self.pantalla.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))

    def dibujar_menu_pausa(self):
        if not getattr(self, 'en_pausa', False): return

        mx, my = pygame.mouse.get_pos()
        subestado = getattr(self, 'pausa_subestado', 'PRINCIPAL')

        # 1. Overlay oscuro (Oscurece el 60% de la pantalla para resaltar la pausa)
        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.pantalla.blit(overlay, (0, 0))

        # 2. El Panel Central
        panel_w, panel_h = 400, 500
        y_panel = ALTO // 2 - panel_h // 2
        panel_rect = pygame.Rect(ANCHO//2 - panel_w//2, y_panel, panel_w, panel_h)
        
        # --- NUEVO: FONDO DE MADERA OSCURECIDO ---
        fondo_panel = self.obtener_textura_ui(panel_w, panel_h, "fondo_mesa", radio=15, tinte_base=(140, 130, 120))
        self.pantalla.blit(fondo_panel, panel_rect.topleft)
        pygame.draw.rect(self.pantalla, (40, 25, 15), panel_rect, 4, border_radius=15) # Borde café oscuro

        # 3. Construcción de Botones según el sub-estado
        if subestado == "PRINCIPAL":
            titulo = self.fuente_tit.render("PAUSA", True, BLANCO)
            self.pantalla.blit(titulo, (ANCHO//2 - titulo.get_width()//2, y_panel + 35))
            botones = [
                (pygame.Rect(ANCHO//2 - 125, y_panel + 120, 250, 50), "REANUDAR"),
                (pygame.Rect(ANCHO//2 - 125, y_panel + 200, 250, 50), "CONFIGURACIÓN"),
                (pygame.Rect(ANCHO//2 - 125, y_panel + 280, 250, 50), "MENÚ PRINCIPAL")
            ]
        elif subestado in ["CONFIGURACION", "CONFIG_PANTALLA", "CONFIG_AUDIO"]:
            titulo = self.fuente_tit.render("AJUSTES", True, BLANCO)
            self.pantalla.blit(titulo, (ANCHO//2 - titulo.get_width()//2, y_panel + 35))
            
            btn_opc1 = pygame.Rect(ANCHO//2 - 150, y_panel + 120, 300, 50)
            btn_opc2 = pygame.Rect(ANCHO//2 - 150, y_panel + 200, 300, 50)
            btn_volver = pygame.Rect(ANCHO//2 - 125, y_panel + 320, 250, 50)

            botones = []
            if subestado == "CONFIGURACION":
                self.btn_pantalla_p = btn_opc1
                self.btn_audio_p = btn_opc2
                self.btn_atras_p = btn_volver
                botones = [(self.btn_pantalla_p, "PANTALLA"), (self.btn_audio_p, "AUDIO"), (self.btn_atras_p, "VOLVER")]
                
            elif subestado == "CONFIG_PANTALLA":
                self.btn_v_ventana_p = btn_opc1
                self.btn_v_completa_p = btn_opc2
                self.btn_atras_p = btn_volver
                botones = [(self.btn_v_ventana_p, "MODO VENTANA"), (self.btn_v_completa_p, "PANTALLA COMPLETA"), (self.btn_atras_p, "VOLVER")]
                
            elif subestado == "CONFIG_AUDIO":
                self.btn_atras_p = btn_volver
                botones = [(self.btn_atras_p, "VOLVER")]
                
                # --- BARRAS DE AUDIO EN PAUSA ---
                self.rect_barra_musica = pygame.Rect(ANCHO//2 - 150, y_panel + 150, 300, 20)
                self.rect_barra_sfx = pygame.Rect(ANCHO//2 - 150, y_panel + 230, 300, 20)
                
                self.pantalla.blit(self.fuente.render(f"MÚSICA: {int(self.volumen_musica*100)}%", True, BLANCO), (ANCHO//2 - 150, y_panel + 125))
                self.pantalla.blit(self.fuente.render(f"EFECTOS: {int(self.volumen_sfx*100)}%", True, BLANCO), (ANCHO//2 - 150, y_panel + 205))
                
                pygame.draw.rect(self.pantalla, (20, 20, 25), self.rect_barra_musica, border_radius=10)
                pygame.draw.rect(self.pantalla, (100, 255, 100), (self.rect_barra_musica.x, self.rect_barra_musica.y, int(300 * self.volumen_musica), 20), border_radius=10)
                
                pygame.draw.rect(self.pantalla, (20, 20, 25), self.rect_barra_sfx, border_radius=10)
                pygame.draw.rect(self.pantalla, (100, 255, 100), (self.rect_barra_sfx.x, self.rect_barra_sfx.y, int(300 * self.volumen_sfx), 20), border_radius=10)
                
                if self.rect_barra_musica.collidepoint((mx, my)) or self.rect_barra_sfx.collidepoint((mx, my)):
                    self.cursor_pide_mano = True

        # Dibujado de botones de Madera
        for rect_btn, texto in botones:
            hover = rect_btn.collidepoint((mx, my))
            if hover: self.cursor_pide_mano = True

            # 1. Sombra exterior (Efecto 3D de madera gruesa)
            pygame.draw.rect(self.pantalla, (15, 10, 5), (rect_btn.x + 4, rect_btn.y + 4, rect_btn.w, rect_btn.h), border_radius=8)
            
            # 2. Textura de madera (Usamos "textura_boton" y le damos un brillo amarillo al pasar el mouse)
            tex_btn = self.obtener_textura_ui(rect_btn.w, rect_btn.h, "textura_boton", radio=8, hover=hover, tinte_hover=(40, 40, 0))
            self.pantalla.blit(tex_btn, rect_btn.topleft)
            
            # 3. Borde del botón
            color_borde = AMARILLO if hover else (40, 25, 15)
            pygame.draw.rect(self.pantalla, color_borde, rect_btn, 3, border_radius=8)
            
            # 4. Texto con sombra para que contraste sobre la madera
            txt_color = BLANCO if hover else (220, 200, 180)
            txt_s = self.fuente.render(texto, True, (20, 10, 5))
            txt = self.fuente.render(texto, True, txt_color)
            
            self.pantalla.blit(txt_s, (rect_btn.centerx - txt_s.get_width()//2 + 2, rect_btn.centery - txt_s.get_height()//2 + 2))
            self.pantalla.blit(txt, (rect_btn.centerx - txt.get_width()//2, rect_btn.centery - txt.get_height()//2))

    def dibujar_fin_juego(self, msg, color):
        # 1. Determinar qué imagen de fondo usar según el mensaje
        if "VICTORIA" in msg:
            if getattr(self, 'ronda_actual', 1) >= 5: 
                clave_img = "bg_final"
            else:
                clave_img = "bg_intermedio"
        else:
            clave_img = "bg_derrota"
            
        # 2. Dibujar imagen estirada y oscurecida (Efecto Cristal)
        img_fondo = self.assets_originales.get(clave_img)
        if img_fondo:
            fondo_escala = pygame.transform.smoothscale(img_fondo, (ANCHO, ALTO))
            self.pantalla.blit(fondo_escala, (0, 0))
            
            filtro = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            filtro.fill((0, 0, 0, 160)) # Oscurece la imagen para que el texto resalte
            self.pantalla.blit(filtro, (0, 0))
        else:
            self.pantalla.fill(NEGRO) # Respaldo de seguridad
            
        # 3. Tus textos originales intactos
        txt = self.fuente_tit.render(msg, True, color)
        self.pantalla.blit(txt, (ANCHO//2 - txt.get_width()//2, ALTO//2 - 50))
        sub = self.fuente.render("HAZ CLIC PARA CONTINUAR", True, BLANCO)
        self.pantalla.blit(sub, (ANCHO//2 - sub.get_width()//2, ALTO//2 + 50))

    def dibujar_menu_acciones(self):
        if self.estado in ["MENU", "MENU_HABILIDADES", "MOVER", "SELECCIONANDO_OBJETIVO", "SELECCIONANDO_OBJETIVO_HABILIDAD"]:
            ux, uy = self.u_activa.px, self.u_activa.py
            
            # =========================================================
            # 1. DEFINIMOS QUÉ MOSTRAR SEGÚN EL ESTADO
            # =========================================================
            es_modo_cancelar = self.estado in ["MOVER", "SELECCIONANDO_OBJETIVO", "SELECCIONANDO_OBJETIVO_HABILIDAD"]
            
            if es_modo_cancelar:
                opciones = ["CANCELAR"]
                alto_caja = 45 # Caja pequeñita solo para 1 botón
            else:
                opciones = ["1. MOVERSE", "2. ATACAR", "3. HABILIDADES"]
                alto_caja = 125 # Caja grande original
            
            ancho_maximo = 0
            for opt in opciones:
                ancho_texto = self.fuente.size(opt)[0]
                if ancho_texto > ancho_maximo:
                    ancho_maximo = ancho_texto
            
            ancho_caja = ancho_maximo + 40
            
            self.rect_menu_acciones_base = pygame.Rect(ux + 40, uy - 75, ancho_caja, alto_caja)
            
            # 2. FONDO SPECIAL (Papel Oscuro)
            color_borde = AMARILLO if self.estado == "MENU" else (150, 120, 80)
            fondo_menu = self.obtener_textura_ui(self.rect_menu_acciones_base.w, self.rect_menu_acciones_base.h, "ui_regular", radio=5, tinte_base=(160, 150, 140))
            self.pantalla.blit(fondo_menu, self.rect_menu_acciones_base.topleft)
            pygame.draw.rect(self.pantalla, color_borde, self.rect_menu_acciones_base, 2, border_radius=5)

            self.botones_acciones = {} 
            mx, my = pygame.mouse.get_pos()

            # 3. DIBUJAR LOS BOTONES INTERNOS
            for i, texto in enumerate(opciones):
                rect_opcion = pygame.Rect(ux + 45, uy - 65 + (i * 28), ancho_caja - 10, 24)
                
                es_clickeable = True
                hover = False
                inactivo = False
                color_txt = (40, 25, 15)
                tinte_hover = (60, 60, 20) # Amarillo para acciones normales
                color_borde_btn = AMARILLO

                # Lógica según el estado del juego
                if es_modo_cancelar:
                    hover = rect_opcion.collidepoint((mx, my))
                    if hover: 
                        self.cursor_pide_mano = True
                        tinte_hover = (100, 20, 20) # Tinte rojo al pasar el mouse por Cancelar
                        color_borde_btn = (255, 100, 100)
                elif self.estado == "MENU":
                    es_clickeable = (self.u_activa.ap > 0)
                    if es_clickeable:
                        hover = rect_opcion.collidepoint((mx, my)) and not getattr(self, 'inspeccionando_unidad', None) and not getattr(self, 'inspeccionando_enemigo', None)
                        if hover: self.cursor_pide_mano = True
                    else:
                        inactivo = True
                        color_txt = (100, 90, 80)
                elif self.estado == "MENU_HABILIDADES":
                    es_habilidad_abierta = (i == 2)
                    inactivo = not es_habilidad_abierta
                    if inactivo: color_txt = (100, 90, 80)
                    if es_habilidad_abierta: hover = True 

                # Renderizar la textura de papel del botón
                tex_btn = self.obtener_textura_ui(rect_opcion.w, rect_opcion.h, "ui_regular", radio=3, hover=hover, inactivo=inactivo, tinte_hover=tinte_hover)
                self.pantalla.blit(tex_btn, rect_opcion.topleft)
                
                if hover:
                    pygame.draw.rect(self.pantalla, color_borde_btn, rect_opcion, 2, border_radius=3)
                else:
                    pygame.draw.rect(self.pantalla, (100, 90, 80), rect_opcion, 2, border_radius=3)
                
                self.pantalla.blit(self.fuente.render(texto, True, color_txt), (rect_opcion.x + 8, rect_opcion.y + 1))
                
                if es_clickeable and not inactivo:
                    self.botones_acciones[i] = rect_opcion

    def dibujar_menu_habilidades(self):
        if self.estado == "MENU_HABILIDADES":
            ux, uy = self.u_activa.px, self.u_activa.py
            habilidades = self.u_activa.plantilla.get("skills", [])
            
            # --- NUEVO: Cálculo dinámico del ancho ---
            ancho_maximo = self.fuente.size("CANCELAR")[0]
            for i, skill in enumerate(habilidades):
                txt_prueba = f"{i+1}. {skill['nombre']} ({skill['costo_mana']}MP)"
                ancho_texto = self.fuente.size(txt_prueba)[0]
                if ancho_texto > ancho_maximo:
                    ancho_maximo = ancho_texto
                    
            ancho_menu = ancho_maximo + 40 # Se adapta al nombre de hechizo más largo

            x_habilidades = ux + 185
            if x_habilidades + ancho_menu > ANCHO:
                # Si choca, lo mandamos a la izquierda del menú principal
                x_habilidades = (ux + 40) - ancho_menu - 10 
                
            # Alto dinámico: Magias + Botón Cancelar + Márgenes
            alto_menu = 15 + (len(habilidades) * 28) + 30 
            
            rect_sub = pygame.Rect(x_habilidades, uy - 75, ancho_menu, alto_menu)
            # 1. FONDO SPECIAL (Papel Oscuro)
            fondo_sub = self.obtener_textura_ui(rect_sub.w, rect_sub.h, "ui_regular", radio=5, tinte_base=(160, 150, 140))
            self.pantalla.blit(fondo_sub, rect_sub.topleft)
            pygame.draw.rect(self.pantalla, AMARILLO, rect_sub, 2, border_radius=5)

            self.botones_habilidades = {}
            mx, my = pygame.mouse.get_pos()

            for i, skill in enumerate(habilidades):
                tiene_mana = self.u_activa.mana >= skill.get("costo_mana", 0)
                tiene_ap = self.u_activa.ap >= skill.get("costo", 1)
                tiene_todo = tiene_mana and tiene_ap
                
                rect_opcion = pygame.Rect(x_habilidades + 5, uy - 65 + (i * 28), ancho_menu - 10, 24)
                
                hover = tiene_todo and rect_opcion.collidepoint((mx, my)) and not getattr(self, 'inspeccionando_unidad', None) and not getattr(self, 'inspeccionando_enemigo', None)
                if hover: self.cursor_pide_mano = True
                
                # 2. BOTONES REGULAR PAPER
                tex_btn = self.obtener_textura_ui(rect_opcion.w, rect_opcion.h, "ui_regular", radio=3, hover=hover, inactivo=not tiene_todo)
                self.pantalla.blit(tex_btn, rect_opcion.topleft)
                if hover: 
                    pygame.draw.rect(self.pantalla, AMARILLO, rect_opcion, 2, border_radius=3)
                else:
                    pygame.draw.rect(self.pantalla, (100, 90, 80), rect_opcion, 2, border_radius=3)

                color_txt = (40, 25, 15) if tiene_todo else (100, 90, 80)
                txt = f"{i+1}. {skill['nombre']} ({skill['costo_mana']}MP)"
                self.pantalla.blit(self.fuente.render(txt, True, color_txt), (rect_opcion.x + 8, rect_opcion.y + 1))
                
                if tiene_todo: self.botones_habilidades[i] = rect_opcion

            # --- EL BOTÓN DE CANCELAR ---
            y_cancelar = uy - 65 + (len(habilidades) * 28) + 8
            rect_canc = pygame.Rect(x_habilidades + 5, y_cancelar, ancho_menu - 10, 24)
            hover_c = rect_canc.collidepoint((mx, my))
            if hover_c: self.cursor_pide_mano = True
            
            # Le pasamos un tinte rojo oscuro para que se note que es cancelar
            tex_canc = self.obtener_textura_ui(rect_canc.w, rect_canc.h, "ui_regular", radio=3, hover=hover_c, tinte_hover=(100, 20, 20))
            self.pantalla.blit(tex_canc, rect_canc.topleft)
            if hover_c: 
                pygame.draw.rect(self.pantalla, (255, 100, 100), rect_canc, 2, border_radius=3)
            else:
                pygame.draw.rect(self.pantalla, (100, 90, 80), rect_canc, 2, border_radius=3)
            
            self.pantalla.blit(self.fuente.render("CANCELAR", True, (40, 25, 15)), (rect_canc.x + 8, rect_canc.y + 1))
            self.botones_habilidades["cancelar"] = rect_canc

    def procesar_danio(self, atacante_nombre, objetivo, cantidad):
        """Embudo central que maneja escudos, daño visual y muertes."""
        
        # >>> AHORA RECIBIMOS EL DAÑO REAL (dano_final) <<<
        muerto, bloqueado, dano_final = objetivo.recibir_danio(cantidad)
        
        if bloqueado:
            self.combat_log.append(f"¡{objetivo.nombre} recibió 0 de daño gracias a su escudo!")
            self.textos_flotantes.append(TextoFlotante("0", objetivo.px, objetivo.py - 30, (255, 215, 0)))
        else:
            # >>> IMPRIMIMOS EL DAÑO FINAL, NO LA CANTIDAD ORIGINAL <<<
            self.combat_log.append(f"-> {objetivo.nombre} recibió {dano_final} de daño.")
            self.textos_flotantes.append(TextoFlotante(f"-{dano_final}", objetivo.px, objetivo.py - 30, (240, 60, 60)))
            
            if muerto:
                if objetivo in self.unidades: 
                    self.unidades.remove(objetivo)
                self.combat_log.append(f"¡{objetivo.nombre} ha sido derrotado por {atacante_nombre}!")

    def aplicar_efecto_habilidad(self, skill, objetivo):
        # 1. Determinar el centro del impacto geométrico
        if isinstance(objetivo, tuple):
            tx, ty = objetivo 
        else:
            tx, ty = objetivo.x, objetivo.y

        # Si la habilidad requiere preparación y no está en fase de explosión:
        if skill.get("turnos_preparacion", 0) > 0 and not skill.get("explotando", False):
            if not hasattr(self, 'zonas_peligro'): self.zonas_peligro = []
            
            # Guardamos la bomba de tiempo en el suelo
            self.zonas_peligro.append({
                'caster': self.u_activa,
                'skill': skill,
                'centro': (tx, ty),
                'radio': skill.get("rng_aoe", 0)
            })
            self.combat_log.append(f"¡{self.u_activa.nombre} comienza a canalizar {skill['nombre']}!")
            
            # Retornamos aquí para abortar el daño. El jefe ya hizo su animación y gastó AP.
            return
        
        # 2. Obtener estadísticas de poder
        stat_base = self.u_activa.mag_total if skill.get("usa_magia", True) else self.u_activa.atk_total
        escalado = skill.get("escalado", 1.0)
        potencia = int(stat_base * escalado)
        
        tipo = skill["tipo"]
        subtipo = skill.get("subtipo", "")
        
        # 3. RECOLECCIÓN DE OBJETIVOS (Soporta Unitarget y Área)
        radio_aoe = skill.get("rng_aoe", 0)
        afectados = []
        
        # Si la habilidad tiene radio > 0, o es tu clásico tipo "aoe" de daño
        if radio_aoe > 0 or tipo == "aoe":
            radio_real = max(1, radio_aoe) 
            self.combat_log.append(f"¡{self.u_activa.nombre} usa {skill['nombre']}!")
            
            # Trazamos el cuadrado de colisión y metemos a todos en la bolsa
            for u in self.unidades:
                dist = max(abs(u.x - tx), abs(u.y - ty))
                if dist <= radio_real:
                    afectados.append(u)
        else:
            # Es un hechizo a un solo objetivo
            if not isinstance(objetivo, tuple):
                if skill.get("auto_casteo", False):
                    # Si es auto-casteo de nacimiento (ej. Grito de Guerra)
                    self.combat_log.append(f"¡{self.u_activa.nombre} usa {skill['nombre']}!")
                    
                elif self.u_activa == objetivo:
                    # Si es una habilidad normal pero el jugador hizo clic en sí mismo
                    self.combat_log.append(f"¡{self.u_activa.nombre} usa {skill['nombre']} sobre sí mismo!")
                    
                else:
                    # Uso normal contra un enemigo o aliado
                    self.combat_log.append(f"¡{self.u_activa.nombre} usa {skill['nombre']} sobre {objetivo.nombre}!")
                afectados.append(objetivo)
                
        # =======================================================
        # 4. APLICAR EFECTOS CON FILTRO INTELIGENTE DE BANDO
        # =======================================================
        for target in afectados:
            es_aliado_del_caster = (target.equipo == self.u_activa.equipo)
            
            # FILTRO A: Curas, Buffs y Maná (Ignoran a los enemigos)
            if tipo in ["cura", "buff", "cura_mana"] and not es_aliado_del_caster:
                continue 
                
            # FILTRO B: Debuffs y Provocar (Ignoran aliados)
            if tipo in ["debuff", "provocar"] and es_aliado_del_caster:
                continue
                
            # FILTRO C: Daño Unitarget (Ignora aliados)
            if tipo == "ataque" and es_aliado_del_caster:
                continue
            
            if tipo == "aoe" and target == self.u_activa:
                continue

            # --- EJECUCIÓN MATEMÁTICA ---
            if tipo in ["ataque", "aoe"]:
                self.procesar_danio(self.u_activa.nombre, target, potencia)
                
            elif tipo == "cura":
                curacion = int(potencia)
                # >>> FIX: Cambiamos hp_max por max_hp para que respete el Nivel Actual <<<
                target.hp = min(target.max_hp, target.hp + curacion) 
                self.textos_flotantes.append(TextoFlotante(f"+{curacion}", target.px, target.py - 30, (60, 220, 100)))

            # >>> NUEVO: RESTAURACIÓN DE MANÁ <<<
            elif tipo == "cura_mana":
                curacion_mana = int(potencia)
                if hasattr(target, 'mana') and hasattr(target, 'mana_max'):
                    target.mana = min(target.mana_max, target.mana + curacion_mana)
                    self.textos_flotantes.append(TextoFlotante(f"+{curacion_mana}", target.px, target.py - 30, (100, 150, 255)))

            elif tipo in ["buff", "debuff"]:
                valor_final = potencia if "escalado" in skill else skill.get("valor", 0)
                nombre_origen = skill.get("nombre", "Desconocido") # Firmamos la habilidad
                
                # >>> NUEVA REGLA DE STACKING: Solo sobreescribe si el Origen es idéntico <<<
                buff_existente = next((b for b in target.buffs if b.get('subtipo') == subtipo and b.get('origen') == nombre_origen), None)
                
                if buff_existente:
                    buff_existente['turnos'] = skill.get("duracion", 2) 
                    buff_existente['valor'] = valor_final
                else:
                    target.buffs.append({
                        'tipo': tipo, 
                        'subtipo': subtipo, 
                        'turnos': skill.get("duracion", 2), 
                        'valor': valor_final,
                        'origen': nombre_origen # Guardamos de dónde vino
                    })
                
                if subtipo == 'escudo':
                    self.textos_flotantes.append(TextoFlotante("ESCUDO", target.px, target.py - 30, (255, 255, 100)))
                else:
                    nombres_flotantes = {
                        "subir_atk": "ATAQUE +", "bajar_atk": "ATAQUE -",
                        "subir_mag": "MAGIA +", "bajar_mag": "MAGIA -",
                        "defensa_up": "DEFENSA +", "provocado": "¡PROVOCADO!"
                    }
                    texto_mostrar = nombres_flotantes.get(subtipo, subtipo.upper())
                    color = (100, 255, 100) if tipo == "buff" else (180, 100, 255)
                    self.textos_flotantes.append(TextoFlotante(texto_mostrar, target.px, target.py - 30, color))
                    
            elif tipo == "provocar":
                nombre_origen = skill.get("nombre", "Provocar")
                buff_existente = next((b for b in target.buffs if b.get('subtipo') == 'provocado' and b.get('origen') == nombre_origen), None)
                
                if buff_existente:
                    buff_existente['turnos'] = skill.get("duracion", 1)
                    buff_existente['target'] = self.u_activa
                else:
                    target.buffs.append({
                        'tipo': 'debuff', 'subtipo': 'provocado', 
                        'turnos': skill.get("duracion", 1), 
                        'target': self.u_activa, 
                        'origen': nombre_origen
                    })
                self.textos_flotantes.append(TextoFlotante("¡PROVOCADO!", target.px, target.py - 30, (255, 50, 50)))
                    
    def resolver_accion_pendiente(self, paquete):
        """Abre la caja en el fotograma exacto del impacto."""
        tipo = paquete.get("tipo")
        atacante = paquete.get("atacante")
        
        if tipo == "ataque_basico":
            objetivo = paquete["objetivo"]
            self.combat_log.append(f"¡{atacante.nombre} ataca con su arma a {objetivo.nombre}!")
            self.procesar_danio(atacante.nombre, objetivo, atacante.atk_total)
            
        elif tipo in ["habilidad", "habilidad_aoe"]:
            skill = paquete["skill"]
            objetivo = paquete["objetivo"]
            
            # Un seguro extra para garantizar que el HUD y log usen al atacante correcto
            u_activa_respaldo = self.u_activa
            self.u_activa = atacante 
            
            self.aplicar_efecto_habilidad(skill, objetivo)
            
            self.u_activa = u_activa_respaldo # Restauramos
            
        # ¡ELIMINAMOS TODO LO DE self.finalizar_turno() DE AQUÍ!

    def preparar_habilidad(self, indice):
        habilidades = self.u_activa.plantilla.get("skills", [])
        if indice < len(habilidades):
            hab = habilidades[indice]
            if self.u_activa.ap >= hab["costo"]:
                self.habilidad_seleccionada = hab
                self.estado = "SELECCIONANDO_OBJETIVO_HABILIDAD"
                print(f"Habilidad lista: {hab['nombre']}")
            else:
                self.error_msg = "¡NO TIENES SUFICIENTE AP!"
                self.error_timer = 90

    def dibujar_baldosa(self, x, y, color=GRIS_TABLERO, relleno=0, asset_key=None):
        px, py = proyectar(x, y)
        
        # Le pedimos al Gestor la imagen usando la palabra clave y el ancho actual de la baldosa
        img_lista = self.obtener_asset(asset_key, BALDOSA_W) if asset_key else None
        
        if img_lista:
            # Calculamos el anclaje central
            img_w, img_h = img_lista.get_size()
            offset_x = px - (img_w // 2)
            offset_y = py - (img_h // 2) + 10 # <-- El ajuste fino de altura
            
            # ¡Estampamos!
            self.pantalla.blit(img_lista, (offset_x, offset_y))
            
            # Tinte translúcido para efectos de Rango (Rojo/Verde)
            if len(color) == 4 and color[3] > 0: 
                # Creamos una llave única para guardar este color y tamaño
                llave = f"tinte_{color}_{BALDOSA_W}_{relleno}"
                if not hasattr(self, 'cache_tintes'): self.cache_tintes = {}
                
                # Si nunca hemos fabricado este tinte, lo creamos y lo guardamos
                if llave not in self.cache_tintes:
                    s = pygame.Surface((BALDOSA_W, BALDOSA_H), pygame.SRCALPHA)
                    pts = [(BALDOSA_W//2, 0), (BALDOSA_W, BALDOSA_H//2), (BALDOSA_W//2, BALDOSA_H), (0, BALDOSA_H//2)]
                    pygame.draw.polygon(s, color, pts, relleno)
                    self.cache_tintes[llave] = s
                    
                # Estampamos la imagen pre-fabricada (Rapidísimo)
                self.pantalla.blit(self.cache_tintes[llave], (px - BALDOSA_W//2, py - BALDOSA_H//2))
                
        else:
            # Fallback 2D original
            pts = [(BALDOSA_W//2, 0), (BALDOSA_W, BALDOSA_H//2), (BALDOSA_W//2, BALDOSA_H), (0, BALDOSA_H//2)]
            if len(color) == 4: 
                llave = f"tinte_vacio_{color}_{BALDOSA_W}_{relleno}"
                if not hasattr(self, 'cache_tintes'): self.cache_tintes = {}
                if llave not in self.cache_tintes:
                    s = pygame.Surface((BALDOSA_W, BALDOSA_H), pygame.SRCALPHA)
                    pygame.draw.polygon(s, color, pts, relleno)
                    self.cache_tintes[llave] = s
                self.pantalla.blit(self.cache_tintes[llave], (px - BALDOSA_W//2, py - BALDOSA_H//2))
            else:
                pts_pantalla = [(px, py - BALDOSA_H//2), (px + BALDOSA_W//2, py), (px, py + BALDOSA_H//2), (px - BALDOSA_W//2, py)]
                pygame.draw.polygon(self.pantalla, color, pts_pantalla, relleno)

    def dibujar_decoracion(self, x, y, asset_key):
        px, py = proyectar(x, y)
        
        # =======================================================
        # >>> ESCALADO VISUAL INDEPENDIENTE <<<
        # =======================================================
        escala = 1.0
        
        # Leemos el nombre para saber qué multiplicador usar
        if "arbol" in str(asset_key):
            escala = 1.5  # 80% más grande que la baldosa (¡Ajusta este número a tu gusto!)
        elif "roca" in str(asset_key):
            escala = 0.7  # Un poco más pequeña que la baldosa
            
        ancho_final = int(BALDOSA_W * escala)
        
        # Obtenemos la imagen ya con el tamaño gigantesco
        img_lista = self.obtener_asset(asset_key, ancho_final)
        
        if img_lista:
            img_w, img_h = img_lista.get_size()
            
            # Anclaje de Objeto (Crece hacia arriba desde la base del rombo)
            # Como la imagen ahora es mucho más ancha, el 'img_w // 2' la centrará perfectamente,
            # haciendo que las ramas sobresalgan por los lados de forma simétrica.
            offset_x = px - (img_w // 2)
            offset_y = py + (BALDOSA_H // 2) - img_h
            
            self.pantalla.blit(img_lista, (offset_x, offset_y))

    def dibujar_barra_vida(self, x, y, ancho, alto, actual, maximo, color_barra):
        """Dibuja una barra de estadísticas con números elásticos que se adaptan a la resolución."""
        factor = ALTO / 750.0
        
        # 1. DIBUJAR EL FONDO DE LA BARRA (Gris oscuro)
        pygame.draw.rect(self.pantalla, (40, 40, 45), (x, y, ancho, alto), border_radius=int(4 * factor))
        
        # 2. CALCULAR EL ANCHO DE LA BARRA DE RELLENO
        if maximo <= 0: maximo = 1
        porcentaje = max(0.0, min(1.0, actual / maximo))
        ancho_relleno = int(ancho * porcentaje)
        
        # Dibujar el relleno (Verde para vida, Azul para maná, etc.)
        if ancho_relleno > 0:
            pygame.draw.rect(self.pantalla, color_barra, (x, y, ancho_relleno, alto), border_radius=int(4 * factor))
        
        # DIBUJAR EL BORDE DE LA BARRA
        pygame.draw.rect(self.pantalla, (20, 20, 25), (x, y, ancho, alto), 1, border_radius=int(4 * factor))

        # 3. >>> FUENTE REACTIVA PARA LOS NÚMEROS DE LA BARRA <<<
        # El tamaño de la letra se acopla directamente al alto de la barra actual.
        # Restamos 2 o 3 píxeles al alto para que el texto siempre quepa por dentro verticalmente.
        tam_letra_barra = max(9, int(alto * 0.85))
        fuente_barra = pygame.font.Font(self.ruta_fuente_reg, tam_letra_barra)
        
        # 4. RENDERIZAR Y CENTRAR EL TEXTO "ACTUAL/MAXIMO"
        txt_stats = f"{actual}/{maximo}"
        img_texto = fuente_barra.render(txt_stats, True, BLANCO)
        
        # Centramos el texto matemáticamente en medio de la barra (Eje X y Eje Y)
        centro_x = x + (ancho - img_texto.get_width()) // 2
        centro_y = y + (alto - img_texto.get_height()) // 2
        
        self.pantalla.blit(img_texto, (centro_x, centro_y))


    def dibujar_hud_enemigo_overhead(self, u):
        # Usamos ALTO / 750 para que la barra siempre flote a la distancia correcta
        escala_visual = ALTO / 750
        
        # Posición reactiva: ix es el centro, iy sube según la escala
        ix, iy = u.px, u.py - (85 * escala_visual) 
        
        # Ancho reactivo: que la barra sea un poco más ancha que la baldosa
        ancho_b = int(BALDOSA_W * 1.2)
        alto_b = int(15 * escala_visual)
        
        # Dibujar la barra (El método dibujar_barra_vida ya lo tienes)
        self.dibujar_barra_vida(ix - ancho_b//2, iy, ancho_b, alto_b, u.hp, u.max_hp, (200, 50, 50))
        
        # --- DIBUJAR BUFFS REACTIVOS ---
        if u.buffs:
            # LÓGICA DE DESBORDAMIENTO: Máximo 4 iconos visibles sobre la cabeza
            max_vis = 4
            mostrar_mas = len(u.buffs) > max_vis
            # Si hay de más, tomamos solo los primeros 3, reservando el último para el "+"
            buffs_visibles = u.buffs[:max_vis - 1] if mostrar_mas else u.buffs
            
            tam_buff = int(18 * escala_visual)
            slot_y = iy + alto_b + 5

            # 1. Dibujamos los estados normales permitidos
            for j, buff in enumerate(buffs_visibles):
                slot_x = (ix - ancho_b//2) + (j * (tam_buff + 4))
                
                subtipo = buff.get('subtipo', '')
                if subtipo == 'escudo':
                    color_b = (255, 215, 0) # Amarillo Dorado
                elif subtipo == 'provocado':
                    color_b = (255, 80, 80) # Rojo Furia
                elif subtipo in ['bajar_atk', 'bajar_mag']:
                    color_b = (180, 100, 255) # Morado Maldición
                else:
                    color_b = (100, 255, 100) # Verde Buff genérico
                    
                pygame.draw.rect(self.pantalla, color_b, (slot_x, slot_y, tam_buff, tam_buff), border_radius=2)
                pygame.draw.rect(self.pantalla, BLANCO, (slot_x, slot_y, tam_buff, tam_buff), 1, border_radius=2)

            # 2. CUADRADITO EXTRA DEL "+" (Si tiene 5 o más efectos)
            if mostrar_mas:
                # Se posiciona exactamente en el cuarto slot (índice 3)
                slot_x_mas = (ix - ancho_b//2) + ((max_vis - 1) * (tam_buff + 4))
                
                # Dibujamos el recuadro gris de exceso
                pygame.draw.rect(self.pantalla, (120, 120, 130), (slot_x_mas, slot_y, tam_buff, tam_buff), border_radius=2)
                pygame.draw.rect(self.pantalla, BLANCO, (slot_x_mas, slot_y, tam_buff, tam_buff), 1, border_radius=2)
                
                # Renderizamos un signo "+" muy pequeño centrado en el recuadro
                fuente_mini = pygame.font.Font(self.ruta_fuente_bold, max(10, int(12 * escala_visual)))
                txt_mas = fuente_mini.render("+", True, BLANCO)
                self.pantalla.blit(txt_mas, (slot_x_mas + (tam_buff - txt_mas.get_width())//2, slot_y + (tam_buff - txt_mas.get_height())//2))

    def dibujar_muro_solido(self, x, y):
        ix, iy = proyectar(x, y)
        alto = 50 # Altura del muro
        
        # Puntos de la base (coinciden exactamente con los bordes de la baldosa)
        b_n = (ix, iy - BALDOSA_H // 2)
        b_e = (ix + BALDOSA_W // 2, iy)
        b_s = (ix, iy + BALDOSA_H // 2)
        b_o = (ix - BALDOSA_W // 2, iy)
        
        # Puntos del techo
        t_n, t_e, t_s, t_o = [(p[0], p[1] - alto) for p in [b_n, b_e, b_s, b_o]]
        
        # Cara Lateral Derecha (Sombra media)
        pygame.draw.polygon(self.pantalla, (60, 60, 70), [b_s, t_s, t_e, b_e])
        # Cara Lateral Izquierda (Sombra fuerte)
        pygame.draw.polygon(self.pantalla, (45, 45, 55), [b_s, t_s, t_o, b_o])
        # Cara Superior (Luz)
        pygame.draw.polygon(self.pantalla, (110, 110, 125), [t_n, t_e, t_s, t_o])
        # Bordes para definir mejor la forma
        pygame.draw.polygon(self.pantalla, (30, 30, 35), [t_n, t_e, t_s, t_o], 1)

    def dibujar_linea_tiempo(self):
        """Dibuja los próximos 5 turnos basados en AV con retratos clickeables."""
        simulacion = []
        for u in self.unidades:
            simulacion.append({'u': u, 'av': u.av_actual})
        
        proximos = []
        for _ in range(5):
            simulacion.sort(key=lambda x: x['av'])
            p = simulacion[0]
            proximos.append(p['u'])
            p['av'] += (10000 / p['u'].vel)

        self.rects_linea_tiempo = [] # >>> NUEVO: Guardamos las colisiones
        mx, my = pygame.mouse.get_pos()

        for i, u in enumerate(proximos):
            x, y = 20, 50 + (i * 60)
            rect_fondo = pygame.Rect(x, y, 50, 50)
            
            # Efecto Hover
            color_borde = AZUL_JUGADOR if u.equipo == 'aliado' else ROJO_ENEMIGO
            if rect_fondo.collidepoint((mx, my)) and not getattr(self, 'cerrando_panel', False):
                color_borde = AMARILLO
                self.cursor_pide_mano = True

            pygame.draw.rect(self.pantalla, (30, 30, 40), rect_fondo, border_radius=5)
            
            # --- DIBUJAR ARTE DEL RETRATO ---
            nombre_limpio = u.nombre.split(" Lv.")[0].lower()
            img_retrato = self.obtener_asset(f"retrato_{nombre_limpio}", 46) # 46px para que deje ver el borde
            
            if img_retrato:
                # Si tienes la imagen, la pega centrada
                self.pantalla.blit(img_retrato, (x + 2, y + 2))
            else:
                # Si no tienes imagen para ese personaje, dibuja su inicial como antes
                self.pantalla.blit(self.fuente.render(u.nombre[0], True, BLANCO), (x+20, y+15))

            # Dibujamos el borde encima de todo
            pygame.draw.rect(self.pantalla, color_borde, rect_fondo, 2, border_radius=5)
            
            # Guardamos el rectángulo asociándolo a la unidad
            self.rects_linea_tiempo.append((rect_fondo, u))
            

    def dibujar_hud_aliado(self):
        """HUD elástico puramente centrado que reduce el tamaño de las tarjetas si la ventana es estrecha."""
        if not hasattr(self, 'orden_fijo_hud'): return

        self.hud_rects = {} 
        factor = ALTO / 750.0
        tamanio_fuente_pequena = max(10, int(12 * factor))
        fuente_pequena = pygame.font.Font(self.ruta_fuente_reg, tamanio_fuente_pequena)
        
        # 1. OBTENEMOS EL RATÓN PARA EL EFECTO HOVER
        mx, my = pygame.mouse.get_pos()
        
        aliados_vivos = [u for u in self.orden_fijo_hud if u in self.unidades]
        total_aliados = len(aliados_vivos)
        if total_aliados == 0: return

        espacio_disponible_x = ANCHO - int(40 * factor)
        
        ancho_tarjeta = min(int(250 * factor), espacio_disponible_x // self.total_aliados_inicio)
        alto_tarjeta = int(ancho_tarjeta * 0.44) 
        separacion = ancho_tarjeta
        
        ancho_total_hud = total_aliados * separacion
        inicio_x = (ANCHO - ancho_total_hud) // 2
        y_pos_base = ALTO - alto_tarjeta - int(15 * factor) # Renombramos a y_pos_base

        tam_letra = max(10, int(ancho_tarjeta * 0.07))
        fuente_hud = pygame.font.Font(self.ruta_fuente_bold, tam_letra)

        idx_dibujo = 0
        for u in self.orden_fijo_hud:
            if u not in self.unidades: continue

            x_pos = inicio_x + (idx_dibujo * separacion)
            
            # =========================================================
            # >>> LÓGICA DE HOVER (ELEVACIÓN) <<<
            # =========================================================
            # Creamos un rectángulo de colisión puramente matemático
            rect_colision = pygame.Rect(x_pos, y_pos_base, ancho_tarjeta - int(5 * factor), alto_tarjeta)
            
            y_pos_real = y_pos_base
            color_bg = (50, 55, 70) if u == self.u_activa else (30, 32, 40)
            
            # Si el ratón toca la tarjeta...
            if rect_colision.collidepoint((mx, my)):
                self.cursor_pide_mano = True # Pedimos la mano al Gestor Maestro
                y_pos_real = y_pos_base - int(8 * factor) # La tarjeta "salta" hacia arriba 8 píxeles
                
                # Opcional: Aclaramos MUY sutilmente el fondo para dar sensación de iluminación sin romper el código de color
                if u != self.u_activa: color_bg = (40, 42, 50) 
                
            # =========================================================

            # Ahora todo el dibujado usa y_pos_real en lugar de y_pos_base
            rect_p = pygame.Rect(x_pos, y_pos_real, ancho_tarjeta - int(5 * factor), alto_tarjeta)
            self.hud_rects[u] = rect_p 
            
            # --- RENDERIZADO INTERNO (Pergamino Optimizado) ---
            img_hud = self.assets_originales.get("ui_pergamino_slots") 
            
            if img_hud:
                es_activa = (u == self.u_activa)
                es_hover = rect_colision.collidepoint((mx, my))
                
                # 1. Creamos una llave única para esta tarjeta y su estado
                llave_hud = f"hud_{rect_p.w}_{rect_p.h}_{es_activa}_{es_hover}"
                if not hasattr(self, 'cache_hud'): self.cache_hud = {}
                
                # 2. Si la imagen NO está en la memoria RAM, la fabricamos (Solo pasa 1 vez)
                if llave_hud not in self.cache_hud:
                    surf_bg = pygame.Surface((rect_p.w, rect_p.h), pygame.SRCALPHA)
                    pygame.draw.rect(surf_bg, (255, 255, 255, 255), surf_bg.get_rect(), border_radius=int(6 * factor))
                    
                    tex_hud = pygame.transform.scale(img_hud, (rect_p.w, rect_p.h))
                    
                    # Colores mágicos: Amarillo si es su turno, un tinte oscuro si está en espera
                    if es_activa: 
                        tex_hud.fill((40, 40, 0), special_flags=pygame.BLEND_RGB_ADD) 
                    else: 
                        tex_hud.fill((160, 160, 150), special_flags=pygame.BLEND_RGB_MULT) 
                        if es_hover: 
                            tex_hud.fill((30, 30, 30), special_flags=pygame.BLEND_RGB_ADD) 
                    
                    surf_bg.blit(tex_hud, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                    
                    # Guardamos la imagen finalizada en la caja fuerte
                    self.cache_hud[llave_hud] = surf_bg
                
                # 3. Pegamos la imagen a 60 FPS sin gastar procesador
                self.pantalla.blit(self.cache_hud[llave_hud], rect_p.topleft)
                
                # Borde del HUD: Amarillo si ataca, Marrón cuero oscuro si descansa
                color_borde = AMARILLO if es_activa else (80, 60, 40)
                pygame.draw.rect(self.pantalla, color_borde, rect_p, max(2, int(3 * factor)), border_radius=int(6 * factor))
            else:
                # Respaldo por si falta el archivo
                pygame.draw.rect(self.pantalla, color_bg, rect_p, border_radius=int(6 * factor))
                if u == self.u_activa:
                    pygame.draw.rect(self.pantalla, AMARILLO, rect_p, int(2 * factor), border_radius=int(6 * factor))
            
            # =======================================================
            # >>> NUEVO: ARTE DEL RETRATO EN EL HUD <<<
            # =======================================================
            radio_p = int(alto_tarjeta * 0.3)
            centro_x = x_pos + radio_p + int(10 * factor)
            centro_y = y_pos_real + (alto_tarjeta // 2)
            
            lado_retrato = radio_p * 2
            rect_retrato = pygame.Rect(centro_x - radio_p, centro_y - radio_p, lado_retrato, lado_retrato)
            
            # Fondo oscuro por si la imagen tiene transparencias
            pygame.draw.rect(self.pantalla, (20, 25, 35), rect_retrato, border_radius=int(6 * factor))
            
            nombre_limpio = u.nombre.split(" Lv.")[0].lower()

            img_retrato = self.obtener_asset(f"retrato_{nombre_limpio}", lado_retrato)
            
            if img_retrato:
                # Si hay imagen (como tu arte con marco dorado), la pegamos pura, sin bordes extra
                self.pantalla.blit(img_retrato, (rect_retrato.x, rect_retrato.y))
            else:
                # Si no hay imagen, dibujamos la inicial y ahí SÍ le ponemos el borde de Pygame
                txt_inicial = fuente_hud.render(u.nombre[0], True, BLANCO)
                self.pantalla.blit(txt_inicial, (centro_x - txt_inicial.get_width() // 2, centro_y - txt_inicial.get_height() // 2))
                
                borde_ret = AMARILLO if u == self.u_activa else AZUL_JUGADOR
                pygame.draw.rect(self.pantalla, borde_ret, rect_retrato, max(1, int(2*factor)), border_radius=int(6 * factor))

            # Contenido textual y barras
            x_contenido = centro_x + radio_p + int(10 * factor)
            
            # >>> NUEVO: Nombre oscuro si es su turno <<<
            color_nombre = (20, 15, 10) if u == self.u_activa else BLANCO
            txt_nombre = fuente_hud.render(u.nombre, True, color_nombre)
            
            self.pantalla.blit(txt_nombre, (x_contenido, y_pos_real + int(8 * factor)))
            
            ancho_barra = (x_pos + ancho_tarjeta) - x_contenido - int(15 * factor)
            alto_barra = max(5, int(alto_tarjeta * 0.15))
            
            # Barra de Vida
            y_vida = y_pos_real + int(alto_tarjeta * 0.35)
            self.dibujar_barra_vida(x_contenido, y_vida, ancho_barra, alto_barra, u.hp, u.max_hp, (40, 180, 40))
            
            # Barra de Maná
            y_mana = y_pos_real + int(alto_tarjeta * 0.58)
            mana_actual = getattr(u, 'mana', 0)
            mana_maximo = getattr(u, 'mana_max', 1)
            if mana_maximo <= 0: mana_maximo = 1
            self.dibujar_barra_vida(x_contenido, y_mana, ancho_barra, alto_barra, mana_actual, mana_maximo, (40, 120, 230))

            # Indicadores de Buffs
            if hasattr(u, 'buffs') and u.buffs:
                x_base_buffs = x_contenido 
                y_base_buffs = y_mana + alto_barra + int(6 * factor)
                
                sq_tam = max(8, int(12 * factor)) 
                separacion_sq = max(10, int(15 * factor))
                
                for i, b in enumerate(u.buffs[:5]): 
                    subtipo = b.get('subtipo', '')
                    if subtipo == 'escudo': color_sq = (255, 215, 0)
                    elif subtipo == 'provocado': color_sq = (255, 80, 80)
                    elif subtipo in ['bajar_atk', 'bajar_mag']: color_sq = (180, 100, 255)
                    else: color_sq = (100, 255, 100) 
                    
                    sq_x = x_base_buffs + (i * separacion_sq) 
                    
                    pygame.draw.rect(self.pantalla, color_sq, (sq_x, y_base_buffs, sq_tam, sq_tam), border_radius=2)
                    pygame.draw.rect(self.pantalla, BLANCO, (sq_x, y_base_buffs, sq_tam, sq_tam), 1, border_radius=2)

            # Texto de AP
            # >>> NUEVO: AP oscuro si es su turno <<<
            color_ap = (20, 15, 10) if u == self.u_activa else (255, 215, 0)
            texto_ap = fuente_pequena.render(f"{u.ap} AP", True, color_ap)
            
            margen_interno = int(10 * factor)
            pos_x_ap = x_pos + ancho_tarjeta - texto_ap.get_width() - margen_interno
            pos_y_ap = y_pos_real + margen_interno
            self.pantalla.blit(texto_ap, (pos_x_ap, pos_y_ap))
            
            idx_dibujo += 1

    def dibujar_minimapa(self):
        mx, my = pygame.mouse.get_pos()
        factor = ALTO / 750.0
        
        w_btn = int(140 * factor)
        h_btn = int(35 * factor)
        self.btn_mapa_rect = pygame.Rect(int(ANCHO * 0.98) - w_btn, int(15 * factor), w_btn, h_btn)
        
        # ==========================================
        # ESTÉTICA VERDE Y HOVER
        # ==========================================
        if not self.mini_abierto:
            bg_btn = (40, 80, 50)       # Verde bosque oscuro (Apagado)
            borde_btn = (150, 150, 150) # Borde gris
        else:
            bg_btn = (60, 120, 70)      # Verde táctico (Encendido)
            borde_btn = (100, 255, 100) # Borde verde brillante
            
        cursor_mano = False
        if self.btn_mapa_rect.collidepoint((mx, my)):
            bg_btn = (80, 150, 90)      # Verde iluminado al pasar el ratón
            borde_btn = BLANCO          # Resplandor blanco
            self.cursor_pide_mano = True

        pygame.draw.rect(self.pantalla, bg_btn, self.btn_mapa_rect, border_radius=5)
        pygame.draw.rect(self.pantalla, borde_btn, self.btn_mapa_rect, 1, border_radius=5)
        
        # Fuente reactiva en CONSOLAS para el botón
        tam_letra_btn = max(13, int(16 * factor)) # Un pelo más chica que el Log porque "MAPA TÁCTICO" es largo
        fuente_btn = pygame.font.Font(self.ruta_fuente_bold, tam_letra_btn)
        txt_btn = fuente_btn.render("MAPA TÁCTICO", True, BLANCO)
        
        # Centrado matemático perfecto del texto dentro del rectángulo del botón
        self.pantalla.blit(txt_btn, (self.btn_mapa_rect.x + (w_btn - txt_btn.get_width()) // 2, 
                                     self.btn_mapa_rect.y + (h_btn - txt_btn.get_height()) // 2))
        
        if self.mini_escala <= 0: return

        # 1. Crear una superficie temporal matemáticamente perfecta
        # Calculamos primero el tamaño de celda reactivo
        cell_size = max(1, int((180 * factor) / CELDAS))
        
        # Y AHORA calculamos el tamaño total multiplicando de vuelta.
        # Esto garantiza que JAMÁS sobren píxeles vacíos en los bordes.
        size_base = cell_size * CELDAS 
        
        surf_mini = pygame.Surface((size_base, size_base), pygame.SRCALPHA)
        surf_mini.fill((20, 20, 35, 200))
        
        # 2. Dibujar el grid y los obstáculos
        for y in range(CELDAS):
            for x in range(CELDAS):
                color_celda = (60, 60, 80, 200) # Grid sutil
                
                # Resaltar si es el Hover actual (Sincronizado con el mapa grande)
                if (x, y) == self.hover_pos:
                    color_celda = (255, 255, 255, 255) # Blanco brillante
                elif (x, y) in self.obstaculos:
                    color_celda = (100, 100, 110, 255) # Gris muro
                
                pygame.draw.rect(surf_mini, color_celda, 
                                 (x * cell_size, y * cell_size, cell_size - 1, cell_size - 1))

        # 3. Dibujar las Unidades (puntos de color)
        for u in self.unidades:
            color_u = AZUL_JUGADOR if u.equipo == 'aliado' else ROJO_ENEMIGO
            centro = (u.x * cell_size + cell_size // 2, u.y * cell_size + cell_size // 2)
            pygame.draw.circle(surf_mini, color_u, centro, cell_size // 3)
            if u == self.u_activa:
                tamanio_mira = int(cell_size * 1.2) # Un cuadrito apenas más grande que el punto
                # Centramos el cuadrito alrededor del punto del personaje
                rect_mira = pygame.Rect(centro[0] - (tamanio_mira // 2), centro[1] - (tamanio_mira // 2), tamanio_mira, tamanio_mira)
                pygame.draw.rect(surf_mini, AMARILLO, rect_mira, 2)

        # 4. APLICAR LA ANIMACIÓN DE EXPANSIÓN
        # Escalamos la superficie entera según la escala actual
        ancho_anim = int(size_base * self.mini_escala)
        alto_anim = int(size_base * self.mini_escala)
        
        if ancho_anim > 0 and alto_anim > 0:
            surf_final = pygame.transform.scale(surf_mini, (ancho_anim, alto_anim))
            # Centramos el minimapa en pantalla
            pos_x = int(ANCHO * 0.98) - ancho_anim 
            pos_y = (ALTO - alto_anim) // 5
            # =======================================================
            # >>> MARCO EXTERIOR DINÁMICO <<<
            # =======================================================
            rect_minimapa = pygame.Rect(pos_x, pos_y, ancho_anim, alto_anim)
            grosor = max(1, int(4 * self.mini_escala)) # El grosor crece suavemente al abrirse
            
            # Inflamos el rectángulo para que el borde nazca hacia AFUERA
            rect_marco = rect_minimapa.inflate(grosor * 2, grosor * 2)
            
            # Dibujamos el marco (Verde oliva oscuro) directamente en la pantalla base
            pygame.draw.rect(self.pantalla, (50, 85, 60), rect_marco, grosor)
            self.pantalla.blit(surf_final, (pos_x, pos_y))

    def dibujar_combat_log(self):
        """Dibuja el botón de log y la ventana emergente animada abajo a la izquierda."""
        mx, my = pygame.mouse.get_pos()
        factor = ALTO / 750
        # --- CÁLCULO SEGURO DEL ANCHO DE TARJETAS ---
        cantidad_personajes_hud = len(self.orden_fijo_hud)
        
        if cantidad_personajes_hud > 0:
            ancho_tarjeta = min(int(250 * factor), (ANCHO - int(40 * factor)) // cantidad_personajes_hud)
        else:
            # Si no hay nadie en la lista aún, usa el tamaño base para no dividir entre 0
            ancho_tarjeta = int(250 * factor)
        alto_hud_tarjeta = int(ancho_tarjeta * 0.44)
        y_techo_hud = ALTO - alto_hud_tarjeta - int(25 * factor)

        # 1. DIBUJAR BOTÓN EN EL EXTREMO INFERIOR IZQUIERDA
        w_btn = int(140 * factor)
        h_btn = int(35 * factor)
        self.btn_log_rect = pygame.Rect(int(20 * factor), y_techo_hud - h_btn - int(15 * factor), w_btn, h_btn)
                
        # ==========================================
        # ESTÉTICA MORADA Y HOVER
        # ==========================================
        if not self.log_abierto:
            bg_btn = (60, 40, 80)       # Morado oscuro (Apagado)
            borde_btn = (150, 150, 150) # Borde gris
        else:
            bg_btn = (90, 60, 120)      # Morado arcano (Encendido)
            borde_btn = (200, 100, 255) # Borde morado brillante (Hace juego con la ventana)
            
        cursor_mano = False
        if self.btn_log_rect.collidepoint((mx, my)):
            bg_btn = (120, 80, 160)     # Morado iluminado al pasar el ratón
            borde_btn = BLANCO          # Resplandor blanco
            self.cursor_pide_mano = True

        pygame.draw.rect(self.pantalla, bg_btn, self.btn_log_rect, border_radius=5)
        pygame.draw.rect(self.pantalla, borde_btn, self.btn_log_rect, 1, border_radius=5)
        
        tam_letra_btn = max(11, int(14 * factor))
        fuente_btn = pygame.font.Font(self.ruta_fuente_bold, tam_letra_btn)
        txt_btn = fuente_btn.render("HISTORIAL", True, BLANCO)
        self.pantalla.blit(txt_btn, (self.btn_log_rect.x + (w_btn - txt_btn.get_width()) // 2, 
                                     self.btn_log_rect.y + (h_btn - txt_btn.get_height()) // 2))

        # 2. DIBUJAR LA VENTANA DEL LOG (Se expande desde abajo a la izquierda)
        w_log = int(220 * factor)
        h_log = int(220 * factor)
        
        w_anim = int(w_log * self.log_escala)
        h_anim = int(h_log * self.log_escala)
        
        if w_anim > 0 and h_anim > 0:
            surf_log = pygame.Surface((w_anim, h_anim), pygame.SRCALPHA)
            
            rect_cuadro = pygame.Rect(0, 0, w_anim, h_anim)
            pygame.draw.rect(surf_log, (25, 27, 38, 230), rect_cuadro, border_radius=10)
            pygame.draw.rect(surf_log, (200, 100, 255), rect_cuadro, 2, border_radius=10) # Borde morado
            
            if self.log_escala > 0.8:
                # 1. FUENTE DINÁMICA DEL HISTORIAL
                tam_letra_log = max(9, int(12 * factor))
                fuente_log = pygame.font.Font(self.ruta_fuente_bold, tam_letra_log)
                salto_linea = int(18 * factor) # Bajamos un poco el salto para dar espacio a los saltos
                
                # 2. CALCULAR ANCHO MÁXIMO DE TEXTO PERMITIDO INSIDE EL CUADRO
                # Dejamos 25px de margen total (12px por lado) para que no toque los bordes morados
                ancho_max_texto = w_anim - int(25 * factor)
                
                # 3. ALGORITMO DE WORD WRAP DE ÚLTIMA HORA
                lineas_procesadas = []
                
                # Procesamos de los más recientes a los más viejos para asegurar que se vean los últimos
                for msg in reversed(self.combat_log):
                    palabras = msg.split(' ')
                    linea_actual = ""
                    lineas_de_este_mensaje = []
                    
                    for palabra in palabras:
                        # Probamos añadir la palabra a la línea actual
                        test_linea = linea_actual + " " + palabra if linea_actual else palabra
                        # Medimos cuántos píxeles reales ocupa en la pantalla con la fuente actual
                        if fuente_log.size(test_linea)[0] <= ancho_max_texto:
                            linea_actual = test_linea
                        else:
                            # Si se pasa del ancho útil, cerramos esta línea y abrimos otra
                            if linea_actual:
                                lineas_de_este_mensaje.append(linea_actual)
                            linea_actual = palabra
                    
                    if linea_actual:
                        lineas_de_este_mensaje.append(linea_actual)
                    
                    # Insertamos las líneas al inicio para mantener el orden cronológico
                    for l in reversed(lineas_de_este_mensaje):
                        lineas_procesadas.insert(0, l)
                        
                    # Capamos el procesamiento si ya llenamos el espacio vertical disponible
                # --- CONTROL DE LÍMITES DEL SCROLL (PROTECCIÓN) ---
                max_lineas_visibles = 10
                
                # No podemos scrollear más arriba de la cantidad de líneas totales que existen
                max_scroll = max(0, len(lineas_procesadas) - max_lineas_visibles)
                if self.log_scroll_offset > max_scroll:
                    self.log_scroll_offset = max_scroll
                
                # 4. RECORTE ELÁSTICO SEGÚN EL SCROLL
                # Si el offset es 0, toma las últimas 10 celdas. Si es 1, se desplaza una hacia arriba.
                fin_indice = len(lineas_procesadas) - self.log_scroll_offset
                inicio_indice = max(0, fin_indice - max_lineas_visibles)
                
                lineas_a_dibujar = lineas_procesadas[inicio_indice:fin_indice]
                
                # Renderizar las líneas resultantes
                for idx, linea in enumerate(lineas_a_dibujar):
                    txt_msg = fuente_log.render(linea, True, (230, 230, 240))
                    surf_log.blit(txt_msg, (int(12 * factor), int(12 * factor) + (idx * salto_linea)))

            # ¡CAMBIO EN LA POSICIÓN DE LA VENTANA!: 
            # Se alinea horizontalmente con el inicio del botón (20px del borde)
            pos_x = int(20 * factor)
            pos_y = self.btn_log_rect.y - h_anim - int(10 * factor)
            self.pantalla.blit(surf_log, (pos_x, pos_y))
            
    def dibujar_mensajes_pantalla(self):
        """Dibuja mensajes de error animados arriba y avisos de estado fijos abajo."""
        
        # =========================================================
        # 1. MENSAJES DE ERROR ANIMADOS (Suben y se desvanecen)
        # =========================================================
        if hasattr(self, 'error_msg') and self.error_msg and hasattr(self, 'error_timer') and self.error_timer > 0:
            factor = ALTO / 1250.0
            tam_fuente = max(24, int(36 * factor)) # Letra grande y en negrita
            fuente_error = pygame.font.Font(self.ruta_fuente_bold, tam_fuente)
            
            # Matemáticas de animación
            tiempo_max = 90.0
            progreso = self.error_timer / tiempo_max 
            if progreso > 1.0: progreso = 1.0 
            
            alpha = 255
            if progreso < 0.5: 
                alpha = int(255 * (progreso * 2)) # Desvanecimiento
                
            desplazamiento_y = int(50 * (1.0 - progreso)) # Sube 50 píxeles
            
            txt_surf = fuente_error.render(self.error_msg, True, (255, 60, 60)) 
            sombra_surf = fuente_error.render(self.error_msg, True, (10, 10, 15))
            
            txt_surf.set_alpha(alpha)
            sombra_surf.set_alpha(alpha)
            
            cx = (ANCHO // 2) - (txt_surf.get_width() // 2)
            cy = int(ALTO * 0.3) - desplazamiento_y 
            
            self.pantalla.blit(sombra_surf, (cx + 3, cy + 3)) # Sombra
            self.pantalla.blit(txt_surf, (cx, cy))            # Texto principal
            if not getattr(self, 'en_pausa', False):
                self.error_timer -= 1
                if self.error_timer <= 0:
                    self.error_msg = ""

        # =========================================================
        # 2. AVISOS DE ESTADO (Tus mensajes originales en la zona inferior)
        # =========================================================
        # Función auxiliar para dibujar los carteles semitransparentes correctamente
        def dibujar_cartel(texto, color_texto):
            factor = ALTO / 750.0
            tam_fuente = max(14, int(20 * factor)) # Letra grande y en negrita
            fuente_mens = pygame.font.Font(self.ruta_fuente_bold, tam_fuente)
            msg_render = fuente_mens.render(texto, True, color_texto)
            rect_m = msg_render.get_rect(center=(ANCHO//2, ALTO - 150))
            
            # Fondo oscuro semitransparente real
            s_fondo = pygame.Surface((rect_m.w + 40, rect_m.h + 20), pygame.SRCALPHA)
            pygame.draw.rect(s_fondo, (0, 0, 0, 180), s_fondo.get_rect(), border_radius=5)
            
            self.pantalla.blit(s_fondo, (rect_m.x - 20, rect_m.y - 10))
            self.pantalla.blit(msg_render, rect_m)

        # Seleccionamos qué mensaje dibujar según el estado
        if self.estado == "SELECCIONANDO_OBJETIVO":
            dibujar_cartel(">>> SELECCIONA UN ENEMIGO <<<", AMARILLO)
            
        elif self.estado == "MOVER":
            # Asumiendo que AZUL_JUGADOR existe, si no, usa (100, 150, 255)
            color_mov = getattr(self, 'AZUL_JUGADOR', (100, 150, 255)) 
            dibujar_cartel(">>> SELECCIONA UNA CASILLA <<<", color_mov)
            
        elif self.estado == "SELECCIONANDO_OBJETIVO_HABILIDAD":
            # Extra: Añadido para que no se quede sin texto al usar magias
            dibujar_cartel(">>> SELECCIONA OBJETIVO PARA HABILIDAD <<<", (180, 100, 255))

        # =========================================================
        # 3. BANNER ANIMADO DE CAMBIO DE TURNO
        # =========================================================
        if hasattr(self, 'turno_pantalla_msg') and getattr(self, 'turno_pantalla_timer', 0) > 0:
            factor = ALTO / 750.0
            tam_fuente_turno = max(26, int(45 * factor)) # Letra muy grande y destacada
            fuente_turno = pygame.font.Font(self.ruta_fuente_bold, tam_fuente_turno)
            
            # Lógica de desvanecimiento: Se mantiene nítido un rato y luego se apaga
            progreso = self.turno_pantalla_timer / 90.0
            alpha = min(255, int(255 * (progreso * 1.5))) 
            
            txt_surf = fuente_turno.render(self.turno_pantalla_msg, True, self.turno_pantalla_color)
            sombra_surf = fuente_turno.render(self.turno_pantalla_msg, True, (10, 10, 15))
            
            # Aplicamos la transparencia
            txt_surf.set_alpha(alpha)
            sombra_surf.set_alpha(alpha)
            
            # Lo centramos horizontalmente y lo ponemos en el tercio superior del mapa
            cx = (ANCHO // 2) - (txt_surf.get_width() // 2)
            cy = int(ALTO * 0.15) 
            
            # Dibujamos con sombra para que contraste con el fondo y los personajes
            self.pantalla.blit(sombra_surf, (cx + 4, cy + 4))
            self.pantalla.blit(txt_surf, (cx, cy))
            
            # Reducimos el tiempo de vida
            self.turno_pantalla_timer -= 1

    def dibujar_detalles_unidad(self):
        """Panel de inspección animado con sistema de pestañas (Habilidades, Objetos, Efectos)."""
        if not hasattr(self, 'scroll_efectos'): self.scroll_efectos = 0
        # Añade btn_up_rel y btn_down_rel a la lista de "None" que tienes arriba
        btn_h_rel, btn_o_rel, btn_v_rel, btn_e_rel, btn_up_rel, btn_down_rel = None, None, None, None, None, None
        if self.inspeccionando_unidad:
            if not hasattr(self, 'panel_anim_escala'): self.panel_anim_escala = 0.0
            if not hasattr(self, 'cerrando_panel'): self.cerrando_panel = False
            if not hasattr(self, 'pestana_detalles'): self.pestana_detalles = None
            
            mx, my = pygame.mouse.get_pos()
            cursor_mano = False 
            
            if self.cerrando_panel:
                self.panel_anim_escala -= 0.25 
                if self.panel_anim_escala <= 0:
                    self.inspeccionando_unidad = None
                    self.cerrando_panel = False
                    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW) 
                    return 
            else:
                self.panel_anim_escala = min(1.0, self.panel_anim_escala + 0.25)

            u = self.inspeccionando_unidad
            factor = ALTO / 750.0
            
            overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, int(150 * self.panel_anim_escala)))
            self.pantalla.blit(overlay, (0,0))
            
            ancho_panel = int(550 * factor)
            alto_panel = int(360 * factor)
            surf_panel = pygame.Surface((ancho_panel, alto_panel), pygame.SRCALPHA)

            fuente_peq = pygame.font.Font(self.ruta_fuente_reg, max(10, int(12 * factor)))
            btn_h_rel, btn_o_rel, btn_v_rel, btn_e_rel = None, None, None, None 

            x_panel_real = (ANCHO - ancho_panel) // 2
            y_panel_real = (ALTO - alto_panel) // 2 - int(50 * factor)
            rel_x, rel_y = mx - x_panel_real, my - y_panel_real

            btn_w, btn_h = int(90 * factor), int(22 * factor)
            mitad_x = int(ancho_panel * 0.5)

            if self.pestana_detalles is None:
                # =======================================================
                # VISTA 1: RESUMEN GENERAL (COLUMNA IZQUIERDA: Stats y Efectos)
                # =======================================================
                # 1. Datos Fijos (Nombre, Vida, Maná)
                surf_panel.blit(self.fuente.render(f"--- {u.nombre} ---", True, BLANCO), (int(30 * factor), int(30 * factor)))
                surf_panel.blit(self.fuente.render(f"VIDA: {int(u.hp)} / {int(u.max_hp)}", True, BLANCO), (int(30 * factor), int(30 * factor) + int(28 * factor)))
                surf_panel.blit(self.fuente.render(f"MANÁ: {int(getattr(u, 'mana', 0))} / {int(getattr(u, 'mana_max', 0))}", True, BLANCO), (int(30 * factor), int(30 * factor) + 2 * int(28 * factor)))

                # 2. Estadísticas Dinámicas (Se pintan de color si están alteradas)
                # Creamos tuplas con: (Etiqueta, Valor_Actual, Valor_Base_Original)
                stats_dinamicas = [
                    ("ATAQUE:", getattr(u, 'atk_total', u.atk), u.plantilla.get('atk', u.atk)),
                    ("P. MÁGICO:", getattr(u, 'mag_total', u.mag), u.plantilla.get('mag', u.mag)),
                    ("VELOCIDAD:", getattr(u, 'vel_total', u.vel), u.plantilla.get('vel', u.vel)),
                    ("RANGO:", getattr(u, 'rango_total', getattr(u, 'rng', 1)), u.plantilla.get('rng', getattr(u, 'rng', 1))),
                    ("MOVIMIENTO:", getattr(u, 'mov_total', getattr(u, 'mov', 3)), u.plantilla.get('mov', getattr(u, 'mov', 3)))
                ]

                for i, (nombre_stat, val_actual, val_base) in enumerate(stats_dinamicas):
                    y_stat = int(30 * factor) + ((i + 3) * int(28 * factor))
                    
                    # Dibujar etiqueta en blanco (ej: "ATAQUE: ")
                    txt_etiqueta = self.fuente.render(nombre_stat + " ", True, BLANCO)
                    surf_panel.blit(txt_etiqueta, (int(30 * factor), y_stat))
                    
                    # Lógica matemática de colores
                    if val_actual > val_base:
                        color_num = (100, 255, 100) # Verde (Buff)
                    elif val_actual < val_base:
                        color_num = (255, 80, 80)   # Rojo (Debuff)
                    else:
                        color_num = BLANCO          # Normal (Sin alteraciones)
                        
                    # Dibujar el número justo donde termina la etiqueta
                    txt_num = self.fuente.render(str(val_actual), True, color_num)
                    surf_panel.blit(txt_num, (int(30 * factor) + txt_etiqueta.get_width(), y_stat))

                # 3. Action Value (AV - Siempre fluctúa, lo dejamos blanco)
                #y_av = int(30 * factor) + (7 * int(28 * factor))
                #surf_panel.blit(self.fuente.render(f"AV: {int(u.av_actual)}", True, BLANCO), (int(30 * factor), y_av))

                # --- NUEVA SECCIÓN: EFECTOS (Debajo de Stats) ---
                # 1. Subimos el bloque entero (antes era 265, ahora es 255)
                off_y_efec = int(255 * factor) 
                surf_panel.blit(self.fuente.render("--- EFECTOS ---", True, (200, 150, 255)), (int(30 * factor), off_y_efec))
                
                # Botón Detalles de Efectos (Morado)
                btn_e_rel = pygame.Rect(int(155 * factor), off_y_efec - int(2 * factor), btn_w, btn_h)
                bg_e, bor_e = (100, 80, 120), BLANCO
                if self.panel_anim_escala >= 1.0 and btn_e_rel.collidepoint((rel_x, rel_y)):
                    bg_e, bor_e, cursor_mano = (120, 100, 140), AMARILLO, True
                pygame.draw.rect(surf_panel, bg_e, btn_e_rel, border_radius=5)
                pygame.draw.rect(surf_panel, bor_e, btn_e_rel, 1, border_radius=5)
                txt_b3 = fuente_peq.render("DETALLES", True, BLANCO)
                centro_y_txt3 = btn_e_rel.y + (btn_e_rel.h - txt_b3.get_height()) // 2
                surf_panel.blit(txt_b3, (btn_e_rel.x + (btn_w - txt_b3.get_width())//2, centro_y_txt3))

                # Dibujamos los cuadraditos de los buffs
                if not u.buffs:
                    surf_panel.blit(self.fuente.render("Ninguno", True, (150, 150, 150)), (int(30 * factor), off_y_efec + int(24 * factor)))
                else:
                    # Lógica de Desbordamiento (Máximo 7. Si hay 8+, dibuja 6 normales y 1 gris con "+")
                    max_vis = 7
                    mostrar_mas = len(u.buffs) > max_vis
                    buffs_resumen = u.buffs[:max_vis - 1] if mostrar_mas else u.buffs
                    
                    for i, b in enumerate(buffs_resumen): 
                        subtipo = b.get('subtipo', '')
                        if subtipo == 'escudo': color_sq = (255, 215, 0)
                        elif subtipo == 'provocado': color_sq = (255, 80, 80)
                        elif subtipo in ['bajar_atk', 'bajar_mag']: color_sq = (180, 100, 255)
                        else: color_sq = (100, 255, 100)
                        
                        sq_x = int(30 * factor) + (i * int(22 * factor))
                        sq_y = off_y_efec + int(24 * factor) 
                        sq_tam = int(16 * factor)
                        
                        pygame.draw.rect(surf_panel, color_sq, (sq_x, sq_y, sq_tam, sq_tam), border_radius=3)
                        pygame.draw.rect(surf_panel, BLANCO, (sq_x, sq_y, sq_tam, sq_tam), 1, border_radius=3)
                    
                    # >>> EL CUADRADITO EXTRA DEL "+" <<<
                    if mostrar_mas:
                        sq_x = int(30 * factor) + ((max_vis - 1) * int(22 * factor))
                        sq_y = off_y_efec + int(24 * factor) 
                        sq_tam = int(16 * factor)
                        
                        pygame.draw.rect(surf_panel, (120, 120, 130), (sq_x, sq_y, sq_tam, sq_tam), border_radius=3) # Color gris especial
                        pygame.draw.rect(surf_panel, BLANCO, (sq_x, sq_y, sq_tam, sq_tam), 1, border_radius=3)
                        
                        # Dibujamos un mini "+" dentro
                        txt_mas = fuente_peq.render("+", True, NEGRO)
                        surf_panel.blit(txt_mas, (sq_x + (sq_tam - txt_mas.get_width())//2, sq_y + (sq_tam - txt_mas.get_height())//2))

                # =======================================================
                # VISTA 1: RESUMEN GENERAL (COLUMNA DERECHA: Habilidades y Objetos)
                # =======================================================
                surf_panel.blit(self.fuente.render("--- HABILIDADES ---", True, AMARILLO), (mitad_x, int(30 * factor)))
                
                btn_h_rel = pygame.Rect(ancho_panel - btn_w - int(20 * factor), int(28 * factor), btn_w, btn_h)
                bg_h, bor_h = (80, 90, 120), BLANCO
                if self.panel_anim_escala >= 1.0 and btn_h_rel.collidepoint((rel_x, rel_y)):
                    bg_h, bor_h, cursor_mano = (100, 110, 140), AMARILLO, True 
                pygame.draw.rect(surf_panel, bg_h, btn_h_rel, border_radius=5)
                pygame.draw.rect(surf_panel, bor_h, btn_h_rel, 1, border_radius=5)
                txt_b1 = fuente_peq.render("DETALLES", True, BLANCO)
                centro_y_txt = btn_h_rel.y + (btn_h_rel.h - txt_b1.get_height()) // 2
                surf_panel.blit(txt_b1, (btn_h_rel.x + (btn_w - txt_b1.get_width())//2, centro_y_txt))

                habilidades = u.plantilla.get("skills", [])
                for i, skill in enumerate(habilidades[:4]):
                    txt_s = self.fuente.render(f"• {skill['nombre']}", True, BLANCO)
                    surf_panel.blit(txt_s, (mitad_x, int(60 * factor) + (i * int(25 * factor))))

                #off_y_obj = int(190 * factor)
                #surf_panel.blit(self.fuente.render("--- OBJETOS ---", True, (100, 255, 100)), (mitad_x, off_y_obj))
                
                #btn_o_rel = pygame.Rect(ancho_panel - btn_w - int(20 * factor), off_y_obj - int(2 * factor), btn_w, btn_h)
                #bg_o, bor_o = (80, 120, 90), BLANCO
                #if self.panel_anim_escala >= 1.0 and btn_o_rel.collidepoint((rel_x, rel_y)):
                #    bg_o, bor_o, cursor_mano = (100, 140, 110), AMARILLO, True
                #pygame.draw.rect(surf_panel, bg_o, btn_o_rel, border_radius=5)
                #pygame.draw.rect(surf_panel, bor_o, btn_o_rel, 1, border_radius=5)
                #txt_b2 = fuente_peq.render("DETALLES", True, BLANCO)
                #centro_y_txt2 = btn_o_rel.y + (btn_o_rel.h - txt_b2.get_height()) // 2
                #surf_panel.blit(txt_b2, (btn_o_rel.x + (btn_w - txt_b2.get_width())//2, centro_y_txt2))
                
                #surf_panel.blit(self.fuente.render("• (Inventario vacío)", True, (150, 150, 150)), (mitad_x, off_y_obj + int(30 * factor)))

            elif self.pestana_detalles == "HABILIDADES":
                # --- VISTA 2: DETALLES DE HABILIDADES ---
                txt_tit = self.fuente.render(f"DETALLES DE HABILIDADES: {u.nombre}", True, AMARILLO)
                surf_panel.blit(txt_tit, (int(ancho_panel/2 - txt_tit.get_width()/2), int(20 * factor)))
                
                habilidades = u.plantilla.get("skills", [])
                for i, skill in enumerate(habilidades):
                    y_base = int(60 * factor) + (i * int(60 * factor))
                    txt_n = self.fuente.render(f"[{i+1}] {skill['nombre'].upper()}  (AP: {skill.get('costo', 1)} | MP: {skill.get('costo_mana', 0)})", True, BLANCO)
                    surf_panel.blit(txt_n, (int(30 * factor), y_base))
                    
                    tipo = skill.get("tipo", "ataque")
                    desc = "Habilidad desconocida."
                    
                    radio = skill.get('rng_aoe', 0)
                    texto_area = f" en un área de {(radio*2)+1}x{(radio*2)+1}" if radio > 0 else ""

                    if tipo in ["ataque", "aoe"]:
                        # 1. Determinamos si usa magia o físico y sacamos su stat actual (con buffs)
                        usa_magia = skill.get("usa_magia", False)
                        stat_actual = getattr(u, 'mag_total', u.mag) if usa_magia else getattr(u, 'atk_total', u.atk)
                        
                        # 2. Calculamos el daño real exacto
                        escalado = skill.get("escalado", 1)
                        dano_final = int(stat_actual * escalado)
                        
                        # 3. Armamos el texto limpio
                        tipo_dano = "Poder mágico" if usa_magia else "Ataque"
                            
                        desc = f"Inflige {dano_final} puntos de daño{texto_area}. Rango: {skill.get('rng', 1)} | Usa: {tipo_dano}"
                        
                    elif tipo == "cura":
                        # La cura generalmente escala con magia
                        stat_magia = getattr(u, 'mag_total', u.mag)
                        escalado = skill.get("escalado", 1)
                        cura_final = int(stat_magia * escalado)
                        texto_area = f" a los aliados en un área de {(radio*2)+1}x{(radio*2)+1}" if radio > 0 else " un aliado"
                        desc = f"Restaura {cura_final} puntos de salud a{texto_area}. Rango: {skill.get('rng', 1)}"

                    elif tipo == "cura_mana":
                        stat_magia = getattr(u, 'mag_total', u.mag)
                        escalado = skill.get("escalado", 1)
                        cura_final = int(stat_magia * escalado)
                        texto_area = f" a los aliados en un área de {(radio*2)+1}x{(radio*2)+1}" if radio > 0 else " un aliado"
                        desc = f"Restaura {cura_final} puntos de Maná a{texto_area}. Rango: {skill.get('rng', 1)}"

                    elif tipo in ["buff", "debuff"]:
                        subtipo = skill.get('subtipo', 'mágico')
                        duracion = skill.get('duracion', 1)
                        
                        # 1. Calculamos la cantidad exacta de la alteración
                        # Si la habilidad tiene un "escalado", calculamos la cantidad basada en la Magia
                        if "escalado" in skill:
                            stat_magia = getattr(u, 'mag_total', u.mag)
                            cantidad = int(stat_magia * skill.get("escalado", 1))
                        else:
                            # Si no escala, buscamos un valor fijo (puedes usar 'poder', 'valor' o 'cantidad' en tu diccionario)
                            cantidad = skill.get('poder', skill.get('valor', 0))
                            
                        # Si hay una cantidad válida, preparamos el texto (ej: " en 15 puntos")
                        texto_cantidad = f" en {cantidad}" if cantidad > 0 else ""
                        
                        traducciones = {
                            "bajar_atk": f"Reduce el Ataque Físico{texto_cantidad}", 
                            "subir_atk": f"Aumenta el Ataque Físico{texto_cantidad}",
                            "bajar_mag": f"Reduce el Poder Mágico{texto_cantidad}", 
                            "subir_mag": f"Aumenta el Poder Mágico{texto_cantidad}",
                            "escudo": "Otorga un Escudo que absorbe el daño", # El escudo no usa la variable cantidad aquí
                            "defensa_up":"Recibe un 30% menos de daño"
                        }
                        
                        efecto_legible = traducciones.get(subtipo, f"Aplica el estado {subtipo}")
                        texto_tiempo = "hasta recibir un impacto." if duracion >= 99 and subtipo == "escudo" else ("de forma permanente." if duracion >= 99 else f"durante {duracion} turnos.")
                        
                        desc = f"{efecto_legible}{texto_area} {texto_tiempo}"
                        
                    elif tipo == "provocar":
                        radio = skill.get('rng_aoe', 1) 
                        texto_area = f" en un área de {(radio*2)+1}x{(radio*2)+1}" if radio > 0 else ""
                        desc = f"Provoca a los enemigos{texto_area} alrededor de él."
                    
                    txt_d = fuente_peq.render(desc, True, (200, 200, 210))
                    surf_panel.blit(txt_d, (int(45 * factor), y_base + int(22 * factor)))

            #elif self.pestana_detalles == "OBJETOS":
                # --- VISTA 3: DETALLES DE OBJETOS ---
            #    txt_tit = self.fuente.render(f"INVENTARIO Y OBJETOS: {u.nombre}", True, (100, 255, 100))
            #    surf_panel.blit(txt_tit, (int(ancho_panel/2 - txt_tit.get_width()/2), int(20 * factor)))
            #    txt_ph = self.fuente.render("Aún no tienes objetos equipados en esta misión.", True, (150, 150, 150))
            #    surf_panel.blit(txt_ph, (int(30 * factor), int(80 * factor)))

            elif self.pestana_detalles == "EFECTOS":
                # --- VISTA 4: DETALLES DE EFECTOS ALTERADOS CON SCROLL ---
                txt_tit = self.fuente.render(f"ESTADOS ACTIVOS: {u.nombre}", True, (200, 150, 255))
                surf_panel.blit(txt_tit, (int(ancho_panel/2 - txt_tit.get_width()/2), int(20 * factor)))
                
                if not u.buffs:
                    txt_ph = self.fuente.render("La unidad está en perfectas condiciones.", True, (150, 150, 150))
                    surf_panel.blit(txt_ph, (int(30 * factor), int(80 * factor)))
                else:
                    nombres_estados = {
                        "escudo": ("ESCUDO DIVINO", (255, 215, 0), "Absorbe todo el daño hasta recibir un impacto."),
                        "provocado": ("PROVOCADO", (255, 80, 80), "Cegado por la ira. Obligado a atacar al provocador."),
                        "bajar_atk": ("ATAQUE DEBILITADO", (180, 100, 255), "El Ataque de esta unidad se ha reducido."),
                        "bajar_mag": ("MAGIA DEBILITADA", (180, 100, 255), "El Poder Mágico de esta unidad se ha reducido."),
                        "subir_atk": ("ATAQUE POTENCIADO", (100, 255, 100), "El Ataque de esta unidad ha aumentado."),
                        "subir_mag": ("MAGIA POTENCIADO", (100, 255, 100), "El Poder Mágico de esta unidad ha aumentado."),
                        "defensa_up": ("DEFENSA POTENCIADA", (100, 255, 100), "La Defensa de esta unidad ha aumentado."),
                    }
                    
                    # =======================================================
                    # >>> LÓGICA MATEMÁTICA DE SCROLL <<<
                    # =======================================================
                    max_items = 4
                    total_buffs = len(u.buffs)
                    
                    # Seguro para que no scrollees más allá del fondo
                    if getattr(self, 'scroll_efectos', 0) > max(0, total_buffs - max_items):
                        self.scroll_efectos = max(0, total_buffs - max_items)
                        
                    inicio = getattr(self, 'scroll_efectos', 0)
                    buffs_visibles = u.buffs[inicio : inicio + max_items]
                    
                    for i, b in enumerate(buffs_visibles):
                        y_base = int(60 * factor) + (i * int(60 * factor))
                        subtipo = b.get('subtipo', 'desconocido')
                        duracion = b.get('turnos', 0)
                        
                        # Extraemos el origen (Si es viejo, dirá Desconocido)
                        origen = b.get('origen', 'Desconocido') 
                        
                        nombre, color, desc = nombres_estados.get(subtipo, (subtipo.upper(), BLANCO, "Efecto mágico desconocido."))
                        
                        txt_tiempo = "Permanente" if duracion >= 99 else f"Quedan {duracion} turnos"
                        
                        # >>> AÑADIMOS [ORIGEN] A LA IMPRESIÓN <<<
                        txt_n = self.fuente.render(f"• {nombre} [{origen}]  ({txt_tiempo})", True, color)
                        surf_panel.blit(txt_n, (int(30 * factor), y_base))
                        
                        txt_d = fuente_peq.render(desc, True, (200, 200, 210))
                        surf_panel.blit(txt_d, (int(45 * factor), y_base + int(25 * factor)))

                    # =======================================================
                    # >>> DIBUJAR FLECHAS DE SCROLL (Solo si hay más de 4) <<<
                    # =======================================================
                    if total_buffs > max_items:
                        btn_s_w, btn_s_h = int(30 * factor), int(20 * factor)
                        x_scroll = ancho_panel - btn_s_w - int(20 * factor)
                        
                        # Flecha Arriba (Se apaga si estás en el tope)
                        btn_up_rel = pygame.Rect(x_scroll, int(60 * factor), btn_s_w, btn_s_h)
                        bg_up, bor_up = ((40, 45, 60), BLANCO) if inicio > 0 else ((30, 30, 30), (100, 100, 100))
                        if inicio > 0 and self.panel_anim_escala >= 1.0 and btn_up_rel.collidepoint((rel_x, rel_y)):
                            bg_up, bor_up, cursor_mano = (70, 75, 90), AMARILLO, True
                        pygame.draw.rect(surf_panel, bg_up, btn_up_rel, border_radius=4)
                        pygame.draw.rect(surf_panel, bor_up, btn_up_rel, 1, border_radius=4)
                        txt_up = fuente_peq.render("▲", True, bor_up)
                        surf_panel.blit(txt_up, (btn_up_rel.x + (btn_s_w - txt_up.get_width())//2, btn_up_rel.y + 2))
                        
                        # Flecha Abajo (Se apaga si llegaste al final)
                        btn_down_rel = pygame.Rect(x_scroll, alto_panel - int(90 * factor), btn_s_w, btn_s_h)
                        bg_down, bor_down = ((40, 45, 60), BLANCO) if inicio < total_buffs - max_items else ((30, 30, 30), (100, 100, 100))
                        if inicio < total_buffs - max_items and self.panel_anim_escala >= 1.0 and btn_down_rel.collidepoint((rel_x, rel_y)):
                            bg_down, bor_down, cursor_mano = (70, 75, 90), AMARILLO, True
                        pygame.draw.rect(surf_panel, bg_down, btn_down_rel, border_radius=4)
                        pygame.draw.rect(surf_panel, bor_down, btn_down_rel, 1, border_radius=4)
                        txt_down = fuente_peq.render("▼", True, bor_down)
                        surf_panel.blit(txt_down, (btn_down_rel.x + (btn_s_w - txt_down.get_width())//2, btn_down_rel.y + 2))

            # =======================================================
            # BOTÓN VOLVER (Compartido por todas las sub-pestañas)
            # =======================================================
            
            if self.pestana_detalles is not None:
                btn_v_rel = pygame.Rect(ancho_panel//2 - int(60 * factor), alto_panel - int(45 * factor), int(120 * factor), int(30 * factor))
                bg_v, bor_v = (150, 50, 50), BLANCO
                if self.panel_anim_escala >= 1.0 and btn_v_rel.collidepoint((rel_x, rel_y)):
                    bg_v, bor_v, cursor_mano = (180, 70, 70), AMARILLO, True
                pygame.draw.rect(surf_panel, bg_v, btn_v_rel, border_radius=5)
                pygame.draw.rect(surf_panel, bor_v, btn_v_rel, 1, border_radius=5)
                txt_v = self.fuente.render("VOLVER", True, BLANCO)
                centro_y_volver = btn_v_rel.y + (btn_v_rel.h - txt_v.get_height()) // 2
                surf_panel.blit(txt_v, (btn_v_rel.x + (btn_v_rel.w - txt_v.get_width())//2, centro_y_volver))


            # ====================================================================
            # >>> APLICAR ESCALA DE ANIMACIÓN Y TRADUCIR COORDENADAS <<<
            # ====================================================================
            ancho_anim = int(ancho_panel * self.panel_anim_escala)
            alto_anim = int(alto_panel * self.panel_anim_escala)
            
            if ancho_anim > 0 and alto_anim > 0:
                # 1. DIBUJAR EL PERGAMINO EXPANDIDO DETRÁS
                w_perg = ancho_anim + int(140 * factor * self.panel_anim_escala)
                h_perg = alto_anim + int(100 * factor * self.panel_anim_escala)
                fondo_perg = self.obtener_fondo_pergamino(w_perg, h_perg, es_enemigo=False)
                
                # >>> NUEVO: Subimos el pergamino 20 píxeles hacia arriba
                y_pergamino = (ALTO - h_perg) // 2 - int(20 * factor)
                self.pantalla.blit(fondo_perg, ((ANCHO - w_perg) // 2, y_pergamino))

                # 2. DIBUJAR LOS TEXTOS ENCIMA
                surf_escalada = pygame.transform.smoothscale(surf_panel, (ancho_anim, alto_anim))
                x_panel = (ANCHO - ancho_anim) // 2
                
                # >>> NUEVO: Subimos los textos 50 píxeles (¡Suben más rápido para centrarse en el papel!)
                y_panel = (ALTO - alto_anim) // 2 - int(50 * factor)
                self.pantalla.blit(surf_escalada, (x_panel, y_panel))
                
                # Actualizamos la zona de clic para cerrar
                self.panel_rect = pygame.Rect((ANCHO - w_perg) // 2, y_pergamino, w_perg, h_perg)

                if self.panel_anim_escala >= 1.0:
                    if btn_h_rel: self.btn_detalles_hab = pygame.Rect(x_panel + btn_h_rel.x, y_panel + btn_h_rel.y, btn_h_rel.w, btn_h_rel.h)
                    if btn_o_rel: self.btn_detalles_obj = pygame.Rect(x_panel + btn_o_rel.x, y_panel + btn_o_rel.y, btn_o_rel.w, btn_o_rel.h)
                    if btn_e_rel: self.btn_detalles_efec = pygame.Rect(x_panel + btn_e_rel.x, y_panel + btn_e_rel.y, btn_e_rel.w, btn_e_rel.h)
                    if btn_v_rel: self.btn_volver_detalles = pygame.Rect(x_panel + btn_v_rel.x, y_panel + btn_v_rel.y, btn_v_rel.w, btn_v_rel.h)
                    if btn_up_rel: self.btn_scroll_up = pygame.Rect(x_panel + btn_up_rel.x, y_panel + btn_up_rel.y, btn_up_rel.w, btn_up_rel.h)
                    if btn_down_rel: self.btn_scroll_down = pygame.Rect(x_panel + btn_down_rel.x, y_panel + btn_down_rel.y, btn_down_rel.w, btn_down_rel.h)
                # --- BOTONES EXTERNOS (Flechas < y >) ---
                self.btn_perfil_izq = pygame.Rect(0, 0, 0, 0)
                self.btn_perfil_der = pygame.Rect(0, 0, 0, 0)
                aliados_vivos = [aliado for aliado in self.orden_fijo_hud if aliado in self.unidades]
                
                if u in aliados_vivos and self.panel_anim_escala >= 1.0 and not self.cerrando_panel:
                    idx = aliados_vivos.index(u)
                    w_b, h_b = int(45 * factor), int(32 * factor)
                    y_btn_abs = y_panel + alto_anim - int(50 * factor)
                    
                    # Cargamos el pergamino de relleno
                    img_slots = self.assets_originales.get("ui_pergamino_slots")

                    # --- FLECHA IZQUIERDA ---
                    if idx > 0:
                        self.btn_perfil_izq = pygame.Rect(x_panel + int(30 * factor), y_btn_abs, w_b, h_b)
                        hover_i = self.btn_perfil_izq.collidepoint((mx, my))
                        if hover_i: cursor_mano = True
                        
                        if img_slots:
                            s_btn = pygame.Surface((w_b, h_b), pygame.SRCALPHA)
                            pygame.draw.rect(s_btn, (255, 255, 255, 255), (0, 0, w_b, h_b), border_radius=5)
                            tex = pygame.transform.scale(img_slots, (w_b, h_b))
                            if hover_i: tex.fill((40, 40, 0), special_flags=pygame.BLEND_RGB_ADD)
                            else: tex.fill((110, 110, 120), special_flags=pygame.BLEND_RGB_MULT)
                            s_btn.blit(tex, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                            self.pantalla.blit(s_btn, self.btn_perfil_izq.topleft)
                        else:
                            pygame.draw.rect(self.pantalla, (50, 55, 75) if hover_i else (30, 32, 45), self.btn_perfil_izq, border_radius=5)
                            
                        pygame.draw.rect(self.pantalla, AMARILLO if hover_i else (80, 60, 40), self.btn_perfil_izq, 2, border_radius=5)
                        txt_i = self.fuente.render("<", True, BLANCO if hover_i else (200, 200, 200))
                        self.pantalla.blit(txt_i, (self.btn_perfil_izq.centerx - txt_i.get_width()//2, self.btn_perfil_izq.centery - txt_i.get_height()//1))

                    # --- FLECHA DERECHA ---
                    if idx < len(aliados_vivos) - 1:
                        self.btn_perfil_der = pygame.Rect(x_panel + ancho_anim - w_b - int(30 * factor), y_btn_abs, w_b, h_b)
                        hover_d = self.btn_perfil_der.collidepoint((mx, my))
                        if hover_d: cursor_mano = True
                        
                        if img_slots:
                            s_btn = pygame.Surface((w_b, h_b), pygame.SRCALPHA)
                            pygame.draw.rect(s_btn, (255, 255, 255, 255), (0, 0, w_b, h_b), border_radius=5)
                            tex = pygame.transform.scale(img_slots, (w_b, h_b))
                            if hover_d: tex.fill((40, 40, 0), special_flags=pygame.BLEND_RGB_ADD)
                            else: tex.fill((110, 110, 120), special_flags=pygame.BLEND_RGB_MULT)
                            s_btn.blit(tex, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                            self.pantalla.blit(s_btn, self.btn_perfil_der.topleft)
                        else:
                            pygame.draw.rect(self.pantalla, (50, 55, 75) if hover_d else (30, 32, 45), self.btn_perfil_der, border_radius=5)

                        pygame.draw.rect(self.pantalla, AMARILLO if hover_d else (80, 60, 40), self.btn_perfil_der, 2, border_radius=5)
                        txt_d = self.fuente.render(">", True, BLANCO if hover_d else (200, 200, 200))
                        self.pantalla.blit(txt_d, (self.btn_perfil_der.centerx - txt_d.get_width()//2, self.btn_perfil_der.centery - txt_d.get_height()//1))

            if self.panel_anim_escala >= 1.0 and not self.cerrando_panel:
                if cursor_mano:
                    self.cursor_pide_mano = True

        else:
            self.panel_anim_escala = 0.0

    def dibujar_detalles_enemigo(self):
        """Panel de inspección de enemigos con información restringida (Niebla de Guerra)."""
        if getattr(self, 'inspeccionando_enemigo', None):
            if not hasattr(self, 'panel_e_anim_escala'): self.panel_e_anim_escala = 0.0
            if not hasattr(self, 'cerrando_panel_e'): self.cerrando_panel_e = False
            if not hasattr(self, 'pestana_detalles_e'): self.pestana_detalles_e = None
            if not hasattr(self, 'scroll_efectos_e'): self.scroll_efectos_e = 0
            
            mx, my = pygame.mouse.get_pos()
            cursor_mano = False 
            
            if self.cerrando_panel_e:
                self.panel_e_anim_escala -= 0.25 
                if self.panel_e_anim_escala <= 0:
                    self.inspeccionando_enemigo = None
                    self.cerrando_panel_e = False
                    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW) 
                    return 
            else:
                self.panel_e_anim_escala = min(1.0, self.panel_e_anim_escala + 0.25)

            u = self.inspeccionando_enemigo
            factor = ALTO / 750.0
            
            overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, int(150 * self.panel_e_anim_escala)))
            self.pantalla.blit(overlay, (0,0))
            
            ancho_panel = int(550 * factor)
            alto_panel = int(360 * factor)
            surf_panel = pygame.Surface((ancho_panel, alto_panel), pygame.SRCALPHA)

            fuente_peq = pygame.font.Font(self.ruta_fuente_reg, max(10, int(12 * factor)))
            btn_h_rel, btn_v_rel, btn_e_rel, btn_up_rel, btn_down_rel = None, None, None, None, None 

            x_panel_real = (ANCHO - ancho_panel) // 2
            y_panel_real = (ALTO - alto_panel) // 2 - int(50 * factor)
            rel_x, rel_y = mx - x_panel_real, my - y_panel_real

            btn_w, btn_h = int(90 * factor), int(22 * factor)
            mitad_x = int(ancho_panel * 0.5)

            if self.pestana_detalles_e is None:
                # =======================================================
                # VISTA 1: RESUMEN ENEMIGO (Sin Maná)
                # =======================================================
                surf_panel.blit(self.fuente.render(f"--- {u.nombre} ---", True, (255, 100, 100)), (int(30 * factor), int(30 * factor)))
                surf_panel.blit(self.fuente.render(f"VIDA: {int(u.hp)} / {int(u.max_hp)}", True, BLANCO), (int(30 * factor), int(30 * factor) + int(28 * factor)))

                # Stats dinámicos con colores (Ocupando el hueco del maná)
                stats_dinamicas = [
                    ("ATAQUE:", getattr(u, 'atk_total', u.atk), u.plantilla.get('atk', u.atk)),
                    ("P. MÁGICO:", getattr(u, 'mag_total', u.mag), u.plantilla.get('mag', u.mag)),
                    ("VELOCIDAD:", getattr(u, 'vel_total', u.vel), u.plantilla.get('vel', u.vel)),
                    ("RANGO:", getattr(u, 'rango_total', getattr(u, 'rng', 1)), u.plantilla.get('rng', getattr(u, 'rng', 1)))
                ]

                for i, (nombre_stat, val_actual, val_base) in enumerate(stats_dinamicas):
                    y_stat = int(30 * factor) + ((i + 2) * int(28 * factor)) # +2 porque eliminamos el maná
                    txt_etiqueta = self.fuente.render(nombre_stat + " ", True, BLANCO)
                    surf_panel.blit(txt_etiqueta, (int(30 * factor), y_stat))
                    
                    if val_actual > val_base: color_num = (100, 255, 100)
                    elif val_actual < val_base: color_num = (255, 80, 80)
                    else: color_num = BLANCO
                        
                    txt_num = self.fuente.render(str(val_actual), True, color_num)
                    surf_panel.blit(txt_num, (int(30 * factor) + txt_etiqueta.get_width(), y_stat))

                # --- SECCIÓN: EFECTOS ---
                off_y_efec = int(230 * factor) # Un poco más arriba para balancear
                surf_panel.blit(self.fuente.render("--- EFECTOS ---", True, (200, 150, 255)), (int(30 * factor), off_y_efec))
                
                btn_e_rel = pygame.Rect(int(155 * factor), off_y_efec - int(2 * factor), btn_w, btn_h)
                bg_e, bor_e = (100, 80, 120), BLANCO
                if self.panel_e_anim_escala >= 1.0 and btn_e_rel.collidepoint((rel_x, rel_y)):
                    bg_e, bor_e, cursor_mano = (120, 100, 140), AMARILLO, True
                pygame.draw.rect(surf_panel, bg_e, btn_e_rel, border_radius=5)
                pygame.draw.rect(surf_panel, bor_e, btn_e_rel, 1, border_radius=5)
                txt_b3 = fuente_peq.render("DETALLES", True, BLANCO)
                surf_panel.blit(txt_b3, (btn_e_rel.x + (btn_w - txt_b3.get_width())//2, btn_e_rel.y + (btn_e_rel.h - txt_b3.get_height()) // 2))

                # Cuadritos de Buffs con Desbordamiento
                if not u.buffs:
                    surf_panel.blit(self.fuente.render("Ninguno", True, (150, 150, 150)), (int(30 * factor), off_y_efec + int(24 * factor)))
                else:
                    max_vis = 7
                    mostrar_mas = len(u.buffs) > max_vis
                    buffs_resumen = u.buffs[:max_vis - 1] if mostrar_mas else u.buffs
                    
                    for i, b in enumerate(buffs_resumen): 
                        subtipo = b.get('subtipo', '')
                        if subtipo == 'escudo': color_sq = (255, 215, 0)
                        elif subtipo == 'provocado': color_sq = (255, 80, 80)
                        elif subtipo in ['bajar_atk', 'bajar_mag']: color_sq = (180, 100, 255)
                        else: color_sq = (100, 255, 100)
                        
                        sq_x, sq_y, sq_tam = int(30 * factor) + (i * int(22 * factor)), off_y_efec + int(24 * factor), int(16 * factor)
                        pygame.draw.rect(surf_panel, color_sq, (sq_x, sq_y, sq_tam, sq_tam), border_radius=3)
                        pygame.draw.rect(surf_panel, BLANCO, (sq_x, sq_y, sq_tam, sq_tam), 1, border_radius=3)
                    
                    if mostrar_mas:
                        sq_x, sq_y, sq_tam = int(30 * factor) + ((max_vis - 1) * int(22 * factor)), off_y_efec + int(24 * factor), int(16 * factor)
                        pygame.draw.rect(surf_panel, (120, 120, 130), (sq_x, sq_y, sq_tam, sq_tam), border_radius=3) 
                        pygame.draw.rect(surf_panel, BLANCO, (sq_x, sq_y, sq_tam, sq_tam), 1, border_radius=3)
                        txt_mas = fuente_peq.render("+", True, NEGRO)
                        surf_panel.blit(txt_mas, (sq_x + (sq_tam - txt_mas.get_width())//2, sq_y + (sq_tam - txt_mas.get_height())//2))

                # --- COLUMNA DERECHA: HABILIDADES (Sin Objetos) ---
                surf_panel.blit(self.fuente.render("--- HABILIDADES ---", True, (255, 150, 100)), (mitad_x, int(30 * factor)))
                
                btn_h_rel = pygame.Rect(ancho_panel - btn_w - int(20 * factor), int(28 * factor), btn_w, btn_h)
                bg_h, bor_h = (120, 60, 60), BLANCO
                if self.panel_e_anim_escala >= 1.0 and btn_h_rel.collidepoint((rel_x, rel_y)):
                    bg_h, bor_h, cursor_mano = (150, 80, 80), AMARILLO, True 
                pygame.draw.rect(surf_panel, bg_h, btn_h_rel, border_radius=5)
                pygame.draw.rect(surf_panel, bor_h, btn_h_rel, 1, border_radius=5)
                txt_b1 = fuente_peq.render("DETALLES", True, BLANCO)
                surf_panel.blit(txt_b1, (btn_h_rel.x + (btn_w - txt_b1.get_width())//2, btn_h_rel.y + (btn_h_rel.h - txt_b1.get_height()) // 2))

                habilidades = u.plantilla.get("skills", [])
                for i, skill in enumerate(habilidades[:5]): # Mostramos hasta 5 habilidades ya que hay espacio
                    txt_s = self.fuente.render(f"• {skill['nombre']}", True, BLANCO)
                    surf_panel.blit(txt_s, (mitad_x, int(60 * factor) + (i * int(35 * factor))))

            elif self.pestana_detalles_e == "HABILIDADES":
                # --- VISTA 2: DETALLES DE HABILIDADES ENEMIGAS (Sin AP/MP) ---
                txt_tit = self.fuente.render(f"INFORMACIÓN TÁCTICA: {u.nombre}", True, (255, 150, 100))
                surf_panel.blit(txt_tit, (int(ancho_panel/2 - txt_tit.get_width()/2), int(20 * factor)))
                
                habilidades = u.plantilla.get("skills", [])
                for i, skill in enumerate(habilidades):
                    y_base = int(60 * factor) + (i * int(60 * factor))
                    # Ocultamos el Maná y el AP
                    txt_n = self.fuente.render(f"• {skill['nombre'].upper()}", True, BLANCO)
                    surf_panel.blit(txt_n, (int(30 * factor), y_base))
                    
                    tipo = skill.get("tipo", "ataque")
                    desc = "Habilidad enemiga."
                    radio = skill.get('rng_aoe', 0)
                    texto_area = f" en un área de {(radio*2)+1}x{(radio*2)+1}" if radio > 0 else ""
                    if tipo in ["ataque", "aoe"]:
                        stat = "Poder Mágico" if skill.get("usa_magia") else "Ataque Físico"
                        desc = f"Inflige daño basado en {stat}{texto_area}"
                    elif tipo == "cura": desc = f"Restaura salud a un aliado. Rango: {skill.get('rng', 1)}"
                    elif tipo in ["buff", "debuff"]:
                        subtipo = skill.get('subtipo', 'mágico')
                        duracion = skill.get('duracion', 1)
                        traducciones = {
                            "bajar_atk": f"Reduce el Ataque Físico", 
                            "subir_atk": f"Aumenta el Ataque Físico",
                            "bajar_mag": f"Reduce el Poder Mágico", 
                            "subir_mag": f"Aumenta el Poder Mágico",
                            "escudo": "Otorga un Escudo que absorbe el daño", 
                            "defensa_up":"Recibe un 30% menos de daño"
                        }
                        
                        efecto_legible = traducciones.get(subtipo, f"Aplica el estado {subtipo}")
                        
                        # 2. Formateamos la duración
                        texto_tiempo = "hasta recibir un impacto." if duracion >= 99 and subtipo == "escudo" else ("de forma permanente." if duracion >= 99 else f"durante {duracion} turnos.")
                        
                        desc = f"{efecto_legible} {texto_tiempo}"
                    elif tipo == "provocar": desc = f"Atrae los ataques dentro del rango {skill.get('rng', 1)}."
                    
                    txt_d = fuente_peq.render(desc, True, (200, 200, 210))
                    surf_panel.blit(txt_d, (int(45 * factor), y_base + int(22 * factor)))

            elif self.pestana_detalles_e == "EFECTOS":
                # --- VISTA 3: EFECTOS CON SCROLL (Idéntico al Aliado) ---
                txt_tit = self.fuente.render(f"ESTADOS ACTIVOS: {u.nombre}", True, (200, 150, 255))
                surf_panel.blit(txt_tit, (int(ancho_panel/2 - txt_tit.get_width()/2), int(20 * factor)))
                
                if not u.buffs:
                    surf_panel.blit(self.fuente.render("La unidad enemiga está intacta.", True, (150, 150, 150)), (int(30 * factor), int(80 * factor)))
                else:
                    nombres_estados = {
                        "escudo": ("ESCUDO", (255, 60, 60), "Absorbe todo el daño hasta recibir un impacto."),
                        "provocado": ("PROVOCADO", (255, 80, 80), "Cegado por la ira. Obligado a atacar al provocador."),
                        "bajar_atk": ("ATAQUE DEBILITADO", (180, 100, 255), "El Daño Físico de esta unidad se ha reducido."),
                        "bajar_mag": ("MAGIA DEBILITADA", (180, 100, 255), "El Poder Mágico de esta unidad se ha reducido."),
                        "subir_atk": ("ATAQUE POTENCIADO", (100, 255, 100), "El Daño Físico de esta unidad ha aumentado.")
                    }
                    
                    max_items = 4
                    total_buffs = len(u.buffs)
                    if getattr(self, 'scroll_efectos_e', 0) > max(0, total_buffs - max_items): self.scroll_efectos_e = max(0, total_buffs - max_items)
                    inicio = getattr(self, 'scroll_efectos_e', 0)
                    buffs_visibles = u.buffs[inicio : inicio + max_items]
                    
                    for i, b in enumerate(buffs_visibles):
                        y_base = int(60 * factor) + (i * int(60 * factor))
                        subtipo = b.get('subtipo', 'desconocido')
                        duracion = b.get('turnos', 0)
                        origen = b.get('origen', 'Desconocido')
                        nombre, color, desc = nombres_estados.get(subtipo, (subtipo.upper(), BLANCO, "Efecto mágico desconocido."))
                        txt_tiempo = "Permanente" if duracion >= 99 else f"Quedan {duracion} turnos"
                        
                        surf_panel.blit(self.fuente.render(f"• {nombre} [{origen}] ({txt_tiempo})", True, color), (int(30 * factor), y_base))
                        surf_panel.blit(fuente_peq.render(desc, True, (200, 200, 210)), (int(45 * factor), y_base + int(25 * factor)))

                    if total_buffs > max_items:
                        btn_s_w, btn_s_h = int(30 * factor), int(20 * factor)
                        x_scroll = ancho_panel - btn_s_w - int(20 * factor)
                        
                        btn_up_rel = pygame.Rect(x_scroll, int(60 * factor), btn_s_w, btn_s_h)
                        bg_up, bor_up = ((60, 45, 45), BLANCO) if inicio > 0 else ((30, 30, 30), (100, 100, 100))
                        if inicio > 0 and self.panel_e_anim_escala >= 1.0 and btn_up_rel.collidepoint((rel_x, rel_y)): bg_up, bor_up, cursor_mano = (90, 50, 50), AMARILLO, True
                        pygame.draw.rect(surf_panel, bg_up, btn_up_rel, border_radius=4); pygame.draw.rect(surf_panel, bor_up, btn_up_rel, 1, border_radius=4)
                        txt_up = fuente_peq.render("▲", True, bor_up)
                        surf_panel.blit(txt_up, (btn_up_rel.x + (btn_s_w - txt_up.get_width())//2, btn_up_rel.y + 2))
                        
                        btn_down_rel = pygame.Rect(x_scroll, alto_panel - int(90 * factor), btn_s_w, btn_s_h)
                        bg_down, bor_down = ((60, 45, 45), BLANCO) if inicio < total_buffs - max_items else ((30, 30, 30), (100, 100, 100))
                        if inicio < total_buffs - max_items and self.panel_e_anim_escala >= 1.0 and btn_down_rel.collidepoint((rel_x, rel_y)): bg_down, bor_down, cursor_mano = (90, 50, 50), AMARILLO, True
                        pygame.draw.rect(surf_panel, bg_down, btn_down_rel, border_radius=4); pygame.draw.rect(surf_panel, bor_down, btn_down_rel, 1, border_radius=4)
                        txt_down = fuente_peq.render("▼", True, bor_down)
                        surf_panel.blit(txt_down, (btn_down_rel.x + (btn_s_w - txt_down.get_width())//2, btn_down_rel.y + 2))

            # --- BOTÓN VOLVER ---
            if self.pestana_detalles_e is not None:
                btn_v_rel = pygame.Rect(ancho_panel//2 - int(60 * factor), alto_panel - int(45 * factor), int(120 * factor), int(30 * factor))
                bg_v, bor_v = (100, 40, 40), BLANCO
                if self.panel_e_anim_escala >= 1.0 and btn_v_rel.collidepoint((rel_x, rel_y)): bg_v, bor_v, cursor_mano = (140, 60, 60), AMARILLO, True
                pygame.draw.rect(surf_panel, bg_v, btn_v_rel, border_radius=5); pygame.draw.rect(surf_panel, bor_v, btn_v_rel, 1, border_radius=5)
                txt_v = self.fuente.render("VOLVER", True, BLANCO)
                surf_panel.blit(txt_v, (btn_v_rel.x + (btn_v_rel.w - txt_v.get_width())//2, btn_v_rel.y + (btn_v_rel.h - txt_v.get_height()) // 2))

            # --- ESCALADO Y TRADUCCIÓN DE RECTÁNGULOS ---
            ancho_anim = int(ancho_panel * self.panel_e_anim_escala)
            alto_anim = int(alto_panel * self.panel_e_anim_escala)
            
            if ancho_anim > 0 and alto_anim > 0:
                # 1. DIBUJAR EL PERGAMINO ROJO EXPANDIDO DETRÁS
                w_perg = ancho_anim + int(140 * factor * self.panel_e_anim_escala)
                h_perg = alto_anim + int(100 * factor * self.panel_e_anim_escala)
                fondo_perg = self.obtener_fondo_pergamino(w_perg, h_perg, es_enemigo=True)
                
                y_pergamino = (ALTO - h_perg) // 2 - int(20 * factor)
                self.pantalla.blit(fondo_perg, ((ANCHO - w_perg) // 2, y_pergamino))

                # 2. DIBUJAR LOS TEXTOS ENCIMA
                surf_escalada = pygame.transform.smoothscale(surf_panel, (ancho_anim, alto_anim))
                x_panel = (ANCHO - ancho_anim) // 2
                y_panel = (ALTO - alto_anim) // 2 - int(50 * factor)
                
                self.pantalla.blit(surf_escalada, (x_panel, y_panel))
                self.panel_rect_e = pygame.Rect((ANCHO - w_perg) // 2, y_pergamino, w_perg, h_perg)

                if self.panel_e_anim_escala >= 1.0:
                    if btn_h_rel: self.btn_detalles_hab_e = pygame.Rect(x_panel + btn_h_rel.x, y_panel + btn_h_rel.y, btn_h_rel.w, btn_h_rel.h)
                    if btn_e_rel: self.btn_detalles_efec_e = pygame.Rect(x_panel + btn_e_rel.x, y_panel + btn_e_rel.y, btn_e_rel.w, btn_e_rel.h)
                    if btn_v_rel: self.btn_volver_detalles_e = pygame.Rect(x_panel + btn_v_rel.x, y_panel + btn_v_rel.y, btn_v_rel.w, btn_v_rel.h)
                    if btn_up_rel: self.btn_scroll_up_e = pygame.Rect(x_panel + btn_up_rel.x, y_panel + btn_up_rel.y, btn_up_rel.w, btn_up_rel.h)
                    if btn_down_rel: self.btn_scroll_down_e = pygame.Rect(x_panel + btn_down_rel.x, y_panel + btn_down_rel.y, btn_down_rel.w, btn_down_rel.h)

            if cursor_mano and not getattr(self, 'cerrando_panel_e', False):
                self.cursor_pide_mano = True
        else:
            self.panel_e_anim_escala = 0.0

    def finalizar_turno(self):
        """Maneja el fin de turno: consume los buffs y recalcula la línea de tiempo."""
        buffs_restantes = []
        for b in self.u_activa.buffs:
            # Si el objetivo del provocar murió, el efecto se disipa instantáneamente
            if b.get('subtipo') == 'provocado' and b.get('target') not in self.unidades:
                continue 
                
            # Descontamos el turno AHORA (justo cuando el personaje termina de actuar)
            b['turnos'] -= 1
            
            # Si aún le queda tiempo (turnos > 0), se mantiene para la próxima
            if b['turnos'] > 0:
                buffs_restantes.append(b)
                
        # Actualizamos la lista limpia
        self.u_activa.buffs = buffs_restantes
        
        # Reseteamos el AP y calculamos cuándo será su próximo turno (AV)
        self.u_activa.ap = 0
        self.u_activa.av_actual += (10000 / self.u_activa.vel)
        
        # Mandamos al motor a buscar al siguiente personaje
        self.estado = "CALCULAR_TURNO"

    def ejecutar(self):
        import random
        self.bloqueo_input = 0 # >>> NUEVO: Inicializamos el temporizador en 0
        
        while True:
            # >>> NUEVO: Reducir el bloqueo cada frame (A 60 FPS, 30 frames = 0.5 segundos)
            if self.bloqueo_input > 0:
                self.bloqueo_input -= 1
            mx, my = pygame.mouse.get_pos()
            self.hover_pos = proyectar_inversa(mx, my)

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
                if self.bloqueo_input > 0:
                    continue
                # =======================================================
                # >>> MOTOR DE BARRAS DE VOLUMEN (DRAG & DROP) <<<
                # =======================================================
                if ev.type == pygame.MOUSEBUTTONUP:
                    self.arrastrando_musica = False
                    self.arrastrando_sfx = False

                if ev.type == pygame.MOUSEMOTION:
                    if getattr(self, 'arrastrando_musica', False):
                        x_rel = ev.pos[0] - self.rect_barra_musica.x
                        self.volumen_musica = max(0.0, min(1.0, x_rel / self.rect_barra_musica.width))
                        pygame.mixer.music.set_volume(self.volumen_musica)
                        
                    elif getattr(self, 'arrastrando_sfx', False):
                        x_rel = ev.pos[0] - self.rect_barra_sfx.x
                        self.volumen_sfx = max(0.0, min(1.0, x_rel / self.rect_barra_sfx.width))
                        # Actualizamos todos los sonidos cargados en RAM al instante
                        if hasattr(self, 'sfx_cache'):
                            for sfx in self.sfx_cache.values():
                                if sfx: sfx.set_volume(self.volumen_sfx)

                if ev.type == pygame.MOUSEBUTTONDOWN:
                    # Detectar si "agarramos" la barra (solo en el submenú de AUDIO)
                    es_config_audio = self.estado == "CONFIG_AUDIO" or (getattr(self, 'en_pausa', False) and getattr(self, 'pausa_subestado', '') == "CONFIG_AUDIO")
                    
                    if es_config_audio:
                        if hasattr(self, 'rect_barra_musica') and self.rect_barra_musica.collidepoint(ev.pos):
                            self.arrastrando_musica = True
                            continue # Cortar evento
                        if hasattr(self, 'rect_barra_sfx') and self.rect_barra_sfx.collidepoint(ev.pos):
                            self.arrastrando_sfx = True
                            continue # Cortar evento

                if ev.type == pygame.MOUSEBUTTONDOWN:
                    # =======================================================
                    # >>> SISTEMA INTELIGENTE DE AUDIO GLOBAL <<<
                    # =======================================================
                    if getattr(self, 'cursor_es_mano', False):
                        # Si era una mano, SEGURO era un botón o menú interactivo
                        self.reproducir_sfx("sfx_click_menu")
                    else:
                        # Si era una flecha normal, y estamos dentro de una partida, es el mapa
                        if self.estado not in ["MENU_PRINCIPAL", "CONFIGURACIONES", "CONFIG_PANTALLA", "CONFIG_AUDIO", "COMO_JUGAR", "VICTORIA", "DERROTA"]:
                            self.reproducir_sfx("sfx_click_mapa")

                    # =======================================================
                    # >>> CLIC EN CAJA DE TUTORIAL <<<
                    # =======================================================
                    if getattr(self, 'es_tutorial', False) and getattr(self, 'tutorial_paso', 0) < len(getattr(self, 'tutorial_textos', [])):
                        
                        # A) Si toca la flecha IZQUIERDA: Retroceder un paso
                        if hasattr(self, 'btn_tut_izq') and self.btn_tut_izq.collidepoint(ev.pos):
                            #self.reproducir_sfx("sfx_click_menu") # Opcional: Sonido
                            self.tutorial_paso -= 1
                            continue
                            
                        # B) Si toca la flecha DERECHA: Avanzar un paso
                        elif hasattr(self, 'btn_tut_der') and self.btn_tut_der.collidepoint(ev.pos):
                            #self.reproducir_sfx("sfx_click_menu")
                            self.tutorial_paso += 1
                            continue
                            
                        # C) Si toca el botón ENTENDIDO: Cierra el tutorial (al superar el límite máximo)
                        elif hasattr(self, 'btn_tut_fin') and self.btn_tut_fin.collidepoint(ev.pos):
                            #self.reproducir_sfx("sfx_click_menu")
                            self.tutorial_paso += 1
                            continue

                    if getattr(self, 'en_pausa', False):
                        mx, my = ev.pos
                        subestado = getattr(self, 'pausa_subestado', 'PRINCIPAL')
                        
                        panel_w, panel_h = 400, 500
                        y_panel = ALTO // 2 - panel_h // 2
                        
                        if subestado == "PRINCIPAL":
                            btn_reanudar = pygame.Rect(ANCHO//2 - 125, y_panel + 120, 250, 50)
                            btn_config = pygame.Rect(ANCHO//2 - 125, y_panel + 200, 250, 50)
                            btn_salir = pygame.Rect(ANCHO//2 - 125, y_panel + 280, 250, 50)
                            
                            if btn_reanudar.collidepoint((mx, my)):
                                self.en_pausa = False
                            elif btn_config.collidepoint((mx, my)):
                                self.pausa_subestado = "CONFIGURACION"
                            elif btn_salir.collidepoint((mx, my)):
                                # Reemplaza "INICIO" por el nombre real de tu estado de menú principal
                                self.cambiar_musica("tema_menu.ogg")
                                self.estado = "MENU_PRINCIPAL" 
                                self.en_pausa = False
                                self.es_tutorial = False
                                if hasattr(self, 'unidades'): self.unidades.clear()
                                if hasattr(self, 'combat_log'): self.combat_log.clear()

                        # >>> 1. LÓGICA DE PAUSA <<<
                        elif subestado == "CONFIGURACION":
                            if hasattr(self, 'btn_pantalla_p') and self.btn_pantalla_p.collidepoint((mx, my)):
                                self.pausa_subestado = "CONFIG_PANTALLA"
                            elif hasattr(self, 'btn_audio_p') and self.btn_audio_p.collidepoint((mx, my)):
                                self.pausa_subestado = "CONFIG_AUDIO"
                            elif hasattr(self, 'btn_atras_p') and self.btn_atras_p.collidepoint((mx, my)):
                                self.pausa_subestado = "PRINCIPAL"
                                
                        elif subestado == "CONFIG_PANTALLA":
                            if hasattr(self, 'btn_v_ventana_p') and self.btn_v_ventana_p.collidepoint((mx, my)):
                                self.aplicar_resolucion("VENTANA")
                            elif hasattr(self, 'btn_v_completa_p') and self.btn_v_completa_p.collidepoint((mx, my)):
                                self.aplicar_resolucion("FULLSCREEN")
                            elif hasattr(self, 'btn_atras_p') and self.btn_atras_p.collidepoint((mx, my)):
                                self.pausa_subestado = "CONFIGURACION"
                                
                        elif subestado == "CONFIG_AUDIO":
                            if hasattr(self, 'btn_atras_p') and self.btn_atras_p.collidepoint((mx, my)):
                                self.pausa_subestado = "CONFIGURACION"
                        
                        # EL SECRETO MAGISTRAL: continue corta la ejecución del evento de clic. 
                        # El ratón jamás tocará las unidades enemigas ni cancelará nada.
                        continue
                    if getattr(self, 'inspeccionando_enemigo', None):
                        # Botón Volver
                        if hasattr(self, 'btn_volver_detalles_e') and self.btn_volver_detalles_e.collidepoint(ev.pos):
                            self.pestana_detalles_e = None
                            self.scroll_efectos_e = 0
                            continue
                            
                        # Pestañas Principales
                        if getattr(self, 'pestana_detalles_e', None) is None:
                            if hasattr(self, 'btn_detalles_hab_e') and self.btn_detalles_hab_e.collidepoint(ev.pos):
                                self.pestana_detalles_e = "HABILIDADES"
                                continue
                            if hasattr(self, 'btn_detalles_efec_e') and self.btn_detalles_efec_e.collidepoint(ev.pos):
                                self.pestana_detalles_e = "EFECTOS"
                                continue
                        
                        # Scroll de Efectos
                        elif self.pestana_detalles_e == "EFECTOS":
                            if hasattr(self, 'btn_scroll_up_e') and self.btn_scroll_up_e.collidepoint(ev.pos):
                                self.scroll_efectos_e = max(0, getattr(self, 'scroll_efectos_e', 0) - 1)
                                continue
                            if hasattr(self, 'btn_scroll_down_e') and self.btn_scroll_down_e.collidepoint(ev.pos):
                                self.scroll_efectos_e = getattr(self, 'scroll_efectos_e', 0) + 1
                                continue
                                
                        # Clic fuera para cerrar
                        if hasattr(self, 'panel_rect_e') and not self.panel_rect_e.collidepoint(ev.pos):
                            self.cerrando_panel_e = True
                        continue # Evita que el clic haga que el jugador camine

                    # MANEJO DEL MENÚ PRINCIPAL
                    if self.btn_mapa_rect.collidepoint(ev.pos):
                        self.mini_abierto = not self.mini_abierto
                        print("Cambiando estado del minimapa")

                    if self.log_abierto and hasattr(self, 'btn_log_rect'):
                        # Definimos el área del cuadro del log (basándonos en su posición real)
                        factor = ALTO / 750.0
                        w_log = int(220 * factor)
                        h_log = int(220 * factor)
                        pos_x = int(20 * factor)
                        pos_y = self.btn_log_rect.y - h_log - int(10 * factor)
                        rect_cuadro_log = pygame.Rect(pos_x, pos_y, w_log, h_log)
                        
                        # Si el mouse está dentro del cuadro transparente del historial
                        if rect_cuadro_log.collidepoint(ev.pos):
                            if ev.button == 4:  # RUEDA ARRIBA: Subir en el historial (ver mensajes viejos)
                                self.log_scroll_offset += 1
                            elif ev.button == 5:  # RUEDA ABAJO: Bajar en el historial (volver a lo nuevo)
                                self.log_scroll_offset = max(0, self.log_scroll_offset - 1)

                    if hasattr(self, 'btn_log_rect') and self.btn_log_rect.collidepoint(ev.pos):
                        self.log_abierto = not self.log_abierto
                        self.log_scroll_offset = 0
                        print(f"Historial de combate cambiado a: {self.log_abierto}")

                    if self.estado == "MENU_PRINCIPAL":
                        if self.btn_jugar.collidepoint(ev.pos):
                            self.iniciar_cinematica(usar_llm=False) # Ahora lleva al sub-menú
                            #self.reproducir_sfx("sfx_click_menu")
                        elif self.btn_instrucciones.collidepoint(ev.pos):
                            # Pantalla de carga y entrar al tutorial
                            self.pantalla.fill(NEGRO)
                            txt_carga = self.fuente_tit.render("PREPARANDO ENTRENAMIENTO...", True, AMARILLO)
                            self.pantalla.blit(txt_carga, (ANCHO//2 - txt_carga.get_width()//2, ALTO//2))
                            pygame.display.flip() 
                            self.cambiar_musica("tema_batalla.ogg")
                            self.generar_tutorial()
                        elif self.btn_config.collidepoint(ev.pos):
                            self.estado = "CONFIGURACIONES"
                        elif self.btn_salir.collidepoint((mx, my)):
                            # Rompe el bucle principal del juego para que termine el proceso limpiamente
                            pygame.quit()
                            sys.exit()
                    # >>> 2. LÓGICA DEL MENÚ PRINCIPAL <<<
                    elif self.estado == "CONFIGURACIONES":
                        if hasattr(self, 'btn_pantalla') and self.btn_pantalla.collidepoint(ev.pos):
                            self.estado = "CONFIG_PANTALLA"
                        elif hasattr(self, 'btn_audio') and self.btn_audio.collidepoint(ev.pos):
                            self.estado = "CONFIG_AUDIO"
                        elif hasattr(self, 'btn_atras') and self.btn_atras.collidepoint(ev.pos):
                            self.estado = "MENU_PRINCIPAL"
                            
                    elif self.estado == "CONFIG_PANTALLA":
                        if hasattr(self, 'btn_v_ventana') and self.btn_v_ventana.collidepoint(ev.pos):
                            self.aplicar_resolucion("VENTANA")
                        elif hasattr(self, 'btn_v_completa') and self.btn_v_completa.collidepoint(ev.pos):
                            self.aplicar_resolucion("FULLSCREEN")
                        elif hasattr(self, 'btn_atras') and self.btn_atras.collidepoint(ev.pos):
                            self.estado = "CONFIGURACIONES"
                            
                    elif self.estado == "CONFIG_AUDIO":
                        if hasattr(self, 'btn_atras') and self.btn_atras.collidepoint(ev.pos):
                            self.estado = "CONFIGURACIONES"
                    elif self.estado == "SELECCION_MODO":
                        if hasattr(self, 'btn_llm') and self.btn_llm.collidepoint(ev.pos):
                            if self.llaves_disponibles:
                                #self.reproducir_sfx("sfx_click_menu")
                                # >>> CAMBIO AQUÍ: Llamamos a iniciar_cinematica
                                self.iniciar_cinematica(usar_llm=True)
                            else:
                                self.error_msg = "¡NO HAY API KEYS EN EL CÓDIGO!"
                                self.error_timer = 90
                                
                        elif hasattr(self, 'btn_basica') and self.btn_basica.collidepoint(ev.pos):
                            #self.reproducir_sfx("sfx_click_menu")
                            # >>> CAMBIO AQUÍ: Llamamos a iniciar_cinematica
                            self.iniciar_cinematica(usar_llm=False)
                            
                        elif hasattr(self, 'btn_volver') and self.btn_volver.collidepoint(ev.pos):
                            #self.reproducir_sfx("sfx_click_menu")
                            self.estado = "MENU_PRINCIPAL"

                    elif self.estado == "CINEMATICA":
                        if ev.type == pygame.MOUSEBUTTONDOWN:
                            # Al hacer clic, forzamos el desvanecimiento inmediato
                            self.cine_fase = "FADE_OUT"
                            self.cine_alpha = 0
                            continue
                    # =========================================================
                    # >>> TRANSICIONES DEL GAUNTLET <<<
                    # =========================================================
                    if self.estado == "VICTORIA":
                        self.ronda_actual += 1
                        if self.ronda_actual > 5:
                            self.estado = "MENU_PRINCIPAL"
                            self.ronda_actual = 1
                            self.unidades.clear()
                            self.cambiar_musica("tema_menu.ogg")
                        else:
                            # Aplicar Curación, Limpieza de Buffs y Crecimiento Asimétrico
                            for aliado in [u for u in self.unidades if u.equipo == 'aliado']:
                                # 1. Curación y Limpieza (Forzamos a int() para evitar decimales molestos)
                                aliado.buffs.clear()
                                aliado.hp = int(min(aliado.max_hp, aliado.hp + (aliado.max_hp * 0.20)))
                                
                                if hasattr(aliado, 'mana'):
                                    aliado.mana = int(min(getattr(aliado, 'mana_max', 0), aliado.mana + (getattr(aliado, 'mana_max', 0) * 0.20)))
                                    
                                aliado.ap = getattr(aliado, 'ap_max', 3)
                                
                                # 2. Crecimiento de Stats (El crecimiento viene con el tanque lleno)
                                crecimiento = aliado.plantilla.get("crecimiento", {})
                                if crecimiento:
                                    crec_hp = crecimiento.get("hp", 0)
                                    crec_mana = crecimiento.get("mana", 0)
                                    
                                    # Aumentamos la capacidad máxima (Hacemos el vaso más grande)
                                    aliado.max_hp += crec_hp
                                    if hasattr(aliado, 'mana_max'):
                                        aliado.mana_max += crec_mana
                                        
                                    # Llenamos esa nueva capacidad adquirida (Echamos más agua)
                                    aliado.hp += crec_hp
                                    if hasattr(aliado, 'mana'):
                                        aliado.mana += crec_mana
                                        
                                    # Aumentamos las bases de combate
                                    aliado.plantilla["atk"] += crecimiento.get("atk", 0)
                                    aliado.plantilla["mag"] += crecimiento.get("mag", 0)
                                    aliado.plantilla["vel"] += crecimiento.get("vel", 0)
                                        
                                    # Aplicamos las bases actualizadas a sus stats reales en el tablero
                                    aliado.atk = aliado.plantilla["atk"]
                                    aliado.mag = aliado.plantilla["mag"]
                                    aliado.vel = aliado.plantilla["vel"]
                                    
                            self.estado = "INTERMEDIO_RONDA"
                        continue 
                        
                    elif self.estado == "INTERMEDIO_RONDA":
                        # Cuando el jugador hace clic en la pantalla negra, generamos el nivel y luchamos
                        self.generar_nivel()
                        continue

                    elif self.estado == "DERROTA":
                        self.ronda_actual = 1
                        self.estado = "MENU_PRINCIPAL"
                        self.unidades.clear()
                        self.cambiar_musica("tema_menu.ogg")
                        self.es_tutorial = False
                        continue

                    elif self.estado == "COMO_JUGAR":
                        self.estado = "MENU_PRINCIPAL"

                    # LÓGICA DE INSPECCIÓN Y CLICS EN JUEGO
                    # LÓGICA DE INSPECCIÓN Y CLICS EN JUEGO
                    elif self.inspeccionando_unidad:
                        aliados_vivos = [aliado for aliado in self.orden_fijo_hud if aliado in self.unidades]
                        idx = aliados_vivos.index(self.inspeccionando_unidad) if self.inspeccionando_unidad in aliados_vivos else -1
                        
                        # 1. BOTONES INTERNOS DE LAS PESTAÑAS (Solo si la animación terminó)
                        if getattr(self, 'panel_anim_escala', 0) >= 1.0 and not getattr(self, 'cerrando_panel', False):
                            
                            # Si estamos en la vista principal
                            if getattr(self, 'pestana_detalles', None) is None:
                                if hasattr(self, 'btn_detalles_hab') and self.btn_detalles_hab.collidepoint(ev.pos):
                                    self.pestana_detalles = "HABILIDADES"
                                    continue # Salta al siguiente evento para no cerrar el panel por error
                                #elif hasattr(self, 'btn_detalles_obj') and self.btn_detalles_obj.collidepoint(ev.pos):
                                #    self.pestana_detalles = "OBJETOS"
                                #    continue
                                elif hasattr(self, 'btn_detalles_efec') and self.btn_detalles_efec.collidepoint(ev.pos):
                                    self.pestana_detalles = "EFECTOS"
                                    continue
                            
                            # Si estamos dentro de una sub-pestaña (Detalles Habilidades u Objetos)
                            else:
                                if hasattr(self, 'btn_volver_detalles') and self.btn_volver_detalles.collidepoint(ev.pos):
                                    self.pestana_detalles = None
                                    continue
                                if self.pestana_detalles == "EFECTOS":
                                    if hasattr(self, 'btn_scroll_up') and self.btn_scroll_up.collidepoint(ev.pos):
                                        self.scroll_efectos = max(0, getattr(self, 'scroll_efectos', 0) - 1)
                                        continue
                                    if hasattr(self, 'btn_scroll_down') and self.btn_scroll_down.collidepoint(ev.pos):
                                        self.scroll_efectos = getattr(self, 'scroll_efectos', 0) + 1
                                        continue
                        
                        # 2. BOTONES EXTERNOS (Flechas Izq/Der)
                        if idx > 0 and hasattr(self, 'btn_perfil_izq') and self.btn_perfil_izq.collidepoint(ev.pos):
                            self.inspeccionando_unidad = aliados_vivos[idx - 1]
                            self.pestana_detalles = None # Resetear la pestaña al cambiar de personaje
                        elif idx < len(aliados_vivos) - 1 and hasattr(self, 'btn_perfil_der') and self.btn_perfil_der.collidepoint(ev.pos):
                            self.inspeccionando_unidad = aliados_vivos[idx + 1]
                            self.pestana_detalles = None
                            
                        # 3. Clic fuera del recuadro principal -> Cierra el panel suavemente
                        elif not self.panel_rect.collidepoint(ev.pos):
                            self.cerrando_panel = True
                            self.pestana_detalles = None # Lo reiniciamos para la próxima vez

                    else:
                        clic_procesado = False
                        
                        # 1. PROBAR CLICS EN EL HUD ALIADO (Las tarjetas de abajo)
                        for u, r in self.hud_rects.items():
                            if r.collidepoint(ev.pos): 
                                self.inspeccionando_unidad = u
                                self.panel_anim_escala = 0.0 
                                self.cerrando_panel = False
                                clic_procesado = True
                                break
                                
                        # 2. PROBAR CLICS EN LA LÍNEA DE TIEMPO (Los cuadros de la izquierda)
                        if not clic_procesado and hasattr(self, 'rects_linea_tiempo'):
                            for r, u in self.rects_linea_tiempo:
                                if r.collidepoint(ev.pos):
                                    if u.equipo == 'aliado':
                                        self.inspeccionando_unidad = u
                                        self.panel_anim_escala = 0.0
                                        self.cerrando_panel = False
                                    else:
                                        self.inspeccionando_enemigo = u
                                        self.panel_e_anim_escala = 0.0
                                        self.cerrando_panel_e = False
                                        self.pestana_detalles_e = None
                                        self.scroll_efectos_e = 0
                                    clic_procesado = True
                                    break

                        # Si no tocó ni el HUD ni la Línea de tiempo, probamos los menús de combate
                        if not clic_procesado:
                            # =========================================================
                            # >>> NUEVO: CLICS EN MENÚS FLOTANTES <<<
                            # =========================================================
                            clic_en_menu = False
                            
                            if self.estado == "MENU" and hasattr(self, 'botones_acciones'):
                                for idx, rect_btn in self.botones_acciones.items():
                                    if rect_btn.collidepoint(ev.pos):
                                        if idx == 0: self.estado = "MOVER"
                                        elif idx == 1: self.estado = "SELECCIONANDO_OBJETIVO"
                                        elif idx == 2: self.estado = "MENU_HABILIDADES"
                                        #self.reproducir_sfx("sfx_click_menu") # Si tienes un sonido de clic
                                        clic_en_menu = True
                                        break
                                        
                            elif self.estado == "MENU_HABILIDADES" and hasattr(self, 'botones_habilidades'):
                                for clave, rect_btn in self.botones_habilidades.items():
                                    if rect_btn.collidepoint(ev.pos):
                                        if clave == "cancelar":
                                            self.estado = "MENU"
                                        else:
                                            # Simulamos que presionaste la tecla!
                                            # Esto recicla TODA tu lógica de auto-casteo y congelamiento que tienes más abajo
                                            evento_tecla = pygame.event.Event(pygame.KEYDOWN, key=getattr(pygame, f"K_{clave+1}"), simulado=True)
                                            pygame.event.post(evento_tecla)
                                            
                                        #self.reproducir_sfx("sfx_click_menu")
                                        clic_en_menu = True
                                        break
                                        
                                # Si no tocó una habilidad, pero hizo clic en el recuadro del Menú Base, cancela
                                if not clic_en_menu and hasattr(self, 'rect_menu_acciones_base') and self.rect_menu_acciones_base.collidepoint(ev.pos):
                                    self.estado = "MENU"
                                    clic_en_menu = True

                            # =====================================================
                            # >>> NUEVO: CLIC EN BOTÓN CANCELAR MOVER/ATACAR <<<
                            # =====================================================
                            elif self.estado in ["MOVER", "SELECCIONANDO_OBJETIVO", "SELECCIONANDO_OBJETIVO_HABILIDAD"] and hasattr(self, 'botones_acciones'):
                                # En estos estados la única opción viva es "CANCELAR" (índice 0)
                                if 0 in self.botones_acciones and self.botones_acciones[0].collidepoint(ev.pos):
                                    # Si estábamos apuntando magia, volvemos al submenú de magias
                                    if self.estado == "SELECCIONANDO_OBJETIVO_HABILIDAD":
                                        self.estado = "MENU_HABILIDADES"
                                    else:
                                        self.estado = "MENU" # Si no, volvemos al menú principal
                                        
                                    self.error_msg = ""
                                    #self.reproducir_sfx("sfx_click_menu")
                                    clic_en_menu = True

                            # Si atrapamos el clic en algún menú flotante, cortamos el evento para no caminar por accidente
                            if clic_en_menu:
                                continue

                            # =========================================================
                            # >>> ABRIR EL PANEL AL HACER CLIC EN UN ENEMIGO <<<
                            # =========================================================
                            # 1. ESCUDO DE UI: Comprobamos si el panel aliado existe, está visible y el ratón lo está tocando
                            clic_en_panel_aliado = hasattr(self, 'panel_rect') and self.panel_rect and self.panel_rect.collidepoint(ev.pos) and getattr(self, 'panel_anim_escala', 0) > 0

                            # >>> FIX: Añadimos 'and not self.inspeccionando_unidad' al final de la línea <<<
                            if self.estado == "MENU" and hasattr(self, 'hover_pos') and self.hover_pos and not clic_en_panel_aliado and not self.inspeccionando_unidad:
                                gx, gy = self.hover_pos
                                enemigo_clic = next((u for u in self.unidades if u.x == gx and u.y == gy and u.equipo == 'enemigo'), None)
                                
                                if enemigo_clic:
                                    self.inspeccionando_enemigo = enemigo_clic
                                    self.panel_e_anim_escala = 0.0
                                    self.cerrando_panel_e = False
                                    self.pestana_detalles_e = None
                                    self.scroll_efectos_e = 0
                                    continue # Cortamos el evento para no caminar hacia él por accidente

                            # --- AQUÍ EMPIEZA TU LÓGICA DE MOVER/ATACAR ---
                            if self.estado == "MOVER":
                                if not self.hover_pos or not (0 <= self.hover_pos[0] <= 14 and 0 <= self.hover_pos[1] <= 14):
                                    self.estado = "MENU"
                                    continue
                                gx, gy = self.hover_pos
                                # Definimos ocupados: muros + todas las unidades
                                unidades_pos = {(u.x, u.y) for u in self.unidades}
                                ocupados = self.obstaculos | unidades_pos
                                
                                # 1. Validar si el destino ya tiene a alguien
                                if (gx, gy) in unidades_pos:
                                    self.error_msg = "¡CASILLA OCUPADA POR OTRA UNIDAD!"
                                    self.error_timer = 90
                                    self.estado = "MENU"
                                else:
                                    # 2. El A* ahora también evita pasar por encima de otras unidades
                                    ruta = a_estrella((self.u_activa.x, self.u_activa.y), (gx, gy), ocupados)
                                    if ruta and len(ruta) <= self.u_activa.mov:
                                        self.u_activa.camino_anim = ruta
                                        self.u_activa.moviendose = True
                                        self.combat_log.append(f"¡{self.u_activa.nombre} se movió!")
                                        self.u_activa.ap -= 1
                                        self.estado = "ANIMANDO"
                                        
                                    else:
                                        self.error_msg = "¡DEMASIADO LEJOS O CAMINO BLOQUEADO!"
                                        self.error_timer = 90
                                        self.estado = "MENU"
                            elif self.estado == "SELECCIONANDO_OBJETIVO":
                                if not self.hover_pos or not (0 <= self.hover_pos[0] <= 14 and 0 <= self.hover_pos[1] <= 14):
                                    self.estado = "MENU"
                                    continue
                                gx, gy = self.hover_pos
                                dist = max(abs(self.u_activa.x - gx), abs(self.u_activa.y - gy))
                                
                                if dist <= getattr(self.u_activa, 'rango_total', 1):
                                    # Buscamos quién está parado en esa casilla
                                    objetivo = next((u for u in self.unidades if u.x == gx and u.y == gy), None)
                                    
                                    # =======================================================
                                    # >>> NUEVO: FILTRO INTELIGENTE PARA ATAQUE BÁSICO <<<
                                    # =======================================================
                                    if objetivo:
                                        if objetivo.equipo != self.u_activa.equipo:
                                            self.u_activa.mirar_hacia(gx, gy)
                                            # 1. Gastamos los recursos AHORA
                                            self.u_activa.ap -= 1 
                                            if hasattr(self.u_activa, 'mana') and hasattr(self.u_activa, 'mana_max'):
                                                self.u_activa.mana = min(self.u_activa.mana_max, self.u_activa.mana + 10)
                                                
                                            # 2. EMPAQUETAMOS LA LÓGICA (No hacemos el daño todavía)
                                            paquete = {'tipo': 'ataque_basico', 'atacante': self.u_activa, 'objetivo': objetivo}
                                            
                                            # 3. Asignamos los 2 sonidos (Ninguno al inicio si embiste, Brinco si es magia)
                                            anim_base = getattr(self.u_activa, 'animacion_base', 'embestida')
                                            sfx_1 = "sfx_brinco" if anim_base == "brinco" else None
                                            sfx_2 = "sfx_ataque" if anim_base == "embestida" else "sfx_magia"
                                            
                                            # 4. Disparamos la animación mandando la caja a viajar
                                            self.u_activa.activar_animacion_visual(anim_base, gx, gy, sfx_inicio=sfx_1, sfx_impacto=sfx_2, paquete=paquete)
                                            
                                            # 5. CONGELAMOS EL JUEGO HASTA QUE TERMINE
                                            self.estado = "ANIMANDO"
                                                
                                        else:
                                            # Es un aliado
                                            self.error_msg = "¡NO PUEDES ATACAR A TUS ALIADOS!"
                                            self.error_timer = 90
                                            self.estado = "MENU"
                                    else:
                                        # La casilla está completamente vacía
                                        self.error_msg = "¡NO HAY NADIE EN ESTA CASILLA!"
                                        self.error_timer = 90
                                        self.estado = "MENU"
                                        
                                else:
                                    self.error_msg = "¡OBJETIVO FUERA DE RANGO!"
                                    self.error_timer = 90
                                    self.estado = "MENU"

                            # --- DENTRO DE MOUSEBUTTONDOWN en ejecutar() ---
                            # --- DENTRO DE MOUSEBUTTONDOWN en ejecutar() ---
                            elif self.estado == "SELECCIONANDO_OBJETIVO_HABILIDAD":
                                if not self.hover_pos or not (0 <= self.hover_pos[0] <= 14 and 0 <= self.hover_pos[1] <= 14):
                                    self.estado = "MENU"
                                    continue
                                gx, gy = self.hover_pos
                                skill = self.habilidad_seleccionada 
                                dist = max(abs(self.u_activa.x - gx), abs(self.u_activa.y - gy))

                                # 1. Validar rango general y Maná
                                if self.u_activa.mana >= skill.get("costo_mana", 0):
                                    if dist <= skill.get("rng", 1):
                                        
                                        # =======================================================
                                        # >>> LÓGICA DE ÁREA DE EFECTO (AoE)
                                        # =======================================================
                                        if skill["tipo"] == "aoe" or skill.get("rng_aoe", 0) > 0:
                                            # Para AoE, permitimos el suelo (siempre que no sea un muro)
                                            if (gx, gy) not in self.obstaculos:
                                                self.u_activa.mirar_hacia(gx, gy)
                                                # 1. Gastamos recursos
                                                self.u_activa.ap -= skill.get("costo", 1)
                                                self.u_activa.mana -= skill.get("costo_mana", 0)
                                                
                                                # 2. EMPAQUETAMOS
                                                paquete = {'tipo': 'habilidad', 'atacante': self.u_activa, 'skill': skill, 'objetivo': (gx, gy)}
                                                
                                                # 3. Sonidos Dobles (Casi todos los hechizos brincan, el impacto depende del diccionario)
                                                anim = skill.get("animacion", "brinco")
                                                sfx_1 = "sfx_brinco" if anim == "brinco" else None
                                                sfx_2 = skill.get("sfx_impacto", "sfx_magia") # Si es escudo, sonará tu "sfx_escudo"
                                                
                                                self.u_activa.activar_animacion_visual(anim, gx, gy, sfx_inicio=sfx_1, sfx_impacto=sfx_2, paquete=paquete)
                                                
                                                # 4. CONGELAMOS
                                                self.estado = "ANIMANDO"
                                            else:
                                                self.error_msg = "¡NO PUEDES LANZAR SOBRE MUROS!"
                                                self.error_timer = 90
                                        
                                        # =======================================================
                                        # >>> LÓGICA UNITARGET (Un Solo Objetivo)
                                        # =======================================================
                                        else:
                                            # Buscamos obligatoriamente una unidad en esa casilla
                                            objetivo = next((u for u in self.unidades if u.x == gx and u.y == gy), None)
                                            
                                            if objetivo:
                                                # <<< SOLUCIÓN BUG 2: FILTRO INTELIGENTE DE FUEGO AMIGO >>>
                                                if skill["tipo"] in ["ataque", "debuff"] and objetivo.equipo == self.u_activa.equipo:
                                                    self.error_msg = "¡NO PUEDES ATACAR A TUS ALIADOS!"
                                                    self.error_timer = 90
                                                    self.estado = "MENU"
                                                    
                                                elif skill["tipo"] in ["cura", "buff"] and objetivo.equipo != self.u_activa.equipo:
                                                    self.error_msg = "¡NO PUEDES CURAR A LOS ENEMIGOS!"
                                                    self.error_timer = 90
                                                    self.estado = "MENU"
                                                    
                                                else:
                                                    # Si pasa el filtro, la habilidad es legal y se ejecuta
                                                    self.u_activa.mirar_hacia(gx, gy)
                                                    # 1. Gastamos recursos
                                                    self.u_activa.ap -= skill.get("costo", 1)
                                                    self.u_activa.mana -= skill.get("costo_mana", 0)
                                                    
                                                    # 2. EMPAQUETAMOS
                                                    paquete = {'tipo': 'habilidad', 'atacante': self.u_activa, 'skill': skill, 'objetivo': objetivo}
                                                    
                                                    # 3. Sonidos Dobles (Casi todos los hechizos brincan, el impacto depende del diccionario)
                                                    anim = skill.get("animacion", "brinco")
                                                    sfx_1 = "sfx_brinco" if anim == "brinco" else None
                                                    sfx_2 = skill.get("sfx_impacto", "sfx_magia") # Si es escudo, sonará tu "sfx_escudo"
                                                    
                                                    self.u_activa.activar_animacion_visual(anim, gx, gy, sfx_inicio=sfx_1, sfx_impacto=sfx_2, paquete=paquete)
                                                    
                                                    # 4. CONGELAMOS
                                                    self.estado = "ANIMANDO"
                                            else:
                                                self.error_msg = "SELECCIONA UNA UNIDAD PARA ESTA HABILIDAD"
                                                self.error_timer = 90
                                                self.estado = "MENU"
                                    else:
                                        self.error_msg = "¡OBJETIVO FUERA DE RANGO!"
                                        self.error_timer = 90
                                        self.estado = "MENU"
                                else:
                                    self.error_msg = f"¡MANÁ INSUFICIENTE! Requiere {skill.get('costo_mana', 0)}"
                                    self.error_timer = 90

                if ev.type == pygame.KEYDOWN:
                    # 1. CANCELAR MODO (Funciona en cualquier estado de selección)
                    if ev.key == pygame.K_ESCAPE:
                        # 1. Si ya estamos en pausa, ESCAPE reanuda el juego
                        if getattr(self, 'en_pausa', False):
                            self.en_pausa = False
                            
                        # 2. Si está seleccionando objetivo de habilidad, retrocede a la lista de habilidades
                        elif self.estado == "SELECCIONANDO_OBJETIVO_HABILIDAD":
                            self.estado = "MENU_HABILIDADES"
                            self.error_msg = ""
                            
                        # 3. Si está moviendo, atacando, o viendo habilidades, cancela y vuelve al menú del personaje
                        elif self.estado in ["MOVER", "SELECCIONANDO_OBJETIVO", "MENU_HABILIDADES"]:
                            self.estado = "MENU"
                            self.error_msg = ""
                            
                        # 4. Si estamos en partida (No en menús de inicio ni pantallas finales), PAUSAR JUEGO
                        elif self.estado not in ["MENU_PRINCIPAL", "CONFIGURACIONES", "CONFIG_PANTALLA", "CONFIG_AUDIO", "COMO_JUGAR", "VICTORIA", "DERROTA", "INTERMEDIO_RONDA", "FIN_PARTIDA_ANIM"]:
                            self.en_pausa = True
                            self.pausa_subestado = "PRINCIPAL"

                    # =========================================================
                    # >>> PUERTA TRASERA (DEBUG: VICTORIA INSTANTÁNEA) <<<
                    # =========================================================
                    if ev.key == pygame.K_l:
                        # Solo funciona si estamos dentro de una partida activa
                        if self.estado not in ["MENU_PRINCIPAL", "CONFIGURACIONES", "COMO_JUGAR"]:
                            # Sobrescribimos la lista de unidades dejando ÚNICAMENTE a los aliados
                            self.unidades = [u for u in self.unidades if u.equipo == 'aliado']
                            
                            # Añadimos un mensaje al historial para confirmar que funcionó
                            self.combat_log.append("¡[DEBUG] PUERTA TRASERA ACTIVADA! Enemigos erradicados.")
                            print("Modo Dios: Victoria forzada.")
                    if self.estado == "MENU_HABILIDADES":
                        habilidades = self.u_activa.plantilla.get("skills", [])
                        
                        # Detectar si presiona 1 o 2 para elegir la habilidad
                        seleccion = None
                        if ev.key == pygame.K_1: seleccion = 0
                        elif ev.key == pygame.K_2: seleccion = 1
                        elif ev.key == pygame.K_3: seleccion = 2
                        elif ev.key == pygame.K_4: seleccion = 3
                        if seleccion is not None and seleccion < len(habilidades):
                            if not getattr(ev, 'simulado', False):
                                self.reproducir_sfx("sfx_click_menu") 
                                
                            habilidad = habilidades[seleccion]
                            
                            # 1. Verificamos AP
                            if self.u_activa.ap >= habilidad.get("costo", 1):
                                # 2. Verificamos Maná
                                if self.u_activa.mana >= habilidad.get("costo_mana", 0):
                                    self.habilidad_seleccionada = habilidad
                                    
                                    # =========================================================
                                    # >>> LA MAGIA DEL AUTO-CASTEO <<<
                                    # =========================================================
                                    # Si la habilidad tiene la etiqueta o es tipo provocar:
                                    if habilidad.get("auto_casteo", False) or habilidad["tipo"] == "provocar":
                                        
                                        # 1. Cobramos los recursos AHORA
                                        self.u_activa.ap -= habilidad.get("costo", 1)
                                        self.u_activa.mana -= habilidad.get("costo_mana", 0)
                                        
                                        # 2. EMPAQUETAMOS para que se ejecute al final
                                        paquete_auto = {'tipo': 'habilidad', 'atacante': self.u_activa, 'skill': habilidad, 'objetivo': self.u_activa}
                                        
                                        # 3. Sonidos y Animación
                                        anim = habilidad.get("animacion", "brinco")
                                        sfx_1 = "sfx_brinco" if anim == "brinco" else None
                                        sfx_2 = habilidad.get("sfx_impacto", "sfx_buffo") 
                                        
                                        self.u_activa.activar_animacion_visual(anim, self.u_activa.x, self.u_activa.y, sfx_inicio=sfx_1, sfx_impacto=sfx_2, paquete=paquete_auto)
                                        
                                        # 4. Congelamos
                                        self.estado = "ANIMANDO"
                                        continue
                                    else:
                                        # Si es un ataque o cura normal, pasamos a modo apuntar
                                        self.estado = "SELECCIONANDO_OBJETIVO_HABILIDAD"
                                        
                                else:
                                    self.error_msg = f"¡MANÁ INSUFICIENTE! (NECESITAS {habilidad.get('costo_mana', 0)} MP)"
                                    self.error_timer = 90
                            else:
                                self.error_msg = "¡AP INSUFICIENTE!"
                                self.error_timer = 90


                if ev.type == pygame.KEYDOWN and self.estado == "MENU":
                    if ev.key == pygame.K_1: 
                        self.estado = "MOVER"
                        self.reproducir_sfx("sfx_click_menu") # <<<
                    if ev.key == pygame.K_2: 
                        self.estado = "SELECCIONANDO_OBJETIVO"
                        self.reproducir_sfx("sfx_click_menu") # <<<
                    if ev.key == pygame.K_3: 
                        if self.u_activa.ap > 0:
                            self.estado = "MENU_HABILIDADES"
                            self.reproducir_sfx("sfx_click_menu") # <<<
                        else:
                            self.error_msg = "¡SIN PUNTOS DE ACCIÓN!"
                            self.error_timer = 90
                    if ev.key == pygame.K_SPACE: 
                        self.finalizar_turno()

            # --- RENDERIZADO SEGÚN ESTADO ---
            # --- Lógica de animación del Log ---
            if self.log_abierto:
                self.log_escala = min(1.0, self.log_escala + 0.17) # Abre en 10 frames
            else:
                self.log_escala = max(0.0, self.log_escala - 0.17) # Cierra en 10 frames

            if self.mini_abierto:
                self.mini_escala = min(1.0, self.mini_escala + 0.17) # Subir a 0.1 para que dure 10 frames
            else:
                self.mini_escala = max(0.0, self.mini_escala - 0.17) # Bajar a 0.1

            if self.estado == "MENU_PRINCIPAL":
                self.dibujar_pantalla_inicial()
                        
            elif self.estado in ["CONFIGURACIONES", "CONFIG_PANTALLA", "CONFIG_AUDIO"]:
                self.dibujar_menu_config()
            elif self.estado == "CINEMATICA":
                self.dibujar_cinematica()
            elif self.estado == "VICTORIA":
                self.dibujar_fin_juego("¡VICTORIA!", (100, 255, 100))
            elif self.estado == "DERROTA":
                self.dibujar_fin_juego("¡DERROTA!", (255, 50, 50))
            elif self.estado == "COMO_JUGAR":
                self.dibujar_fin_juego("1: Mover | 2: Atacar | HUD: Stats", BLANCO)
            elif self.estado == "INTERMEDIO_RONDA":
                # 1. DIBUJAR FONDO CON IMAGEN Y FILTRO
                img_fondo = self.assets_originales.get("bg_intermedio")
                if img_fondo:
                    fondo_escala = pygame.transform.smoothscale(img_fondo, (ANCHO, ALTO))
                    self.pantalla.blit(fondo_escala, (0, 0))
                    
                    filtro = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
                    filtro.fill((0, 0, 0, 190)) # Más oscuro (190) para que se lea el texto largo
                    self.pantalla.blit(filtro, (0, 0))
                else:
                    self.pantalla.fill((15, 15, 20)) # Negro muy oscuro de respaldo
                
                # 2. TUS TEXTOS ORIGINALES INTACTOS
                tit = self.fuente.render(f"RONDA {self.ronda_actual - 1} COMPLETADA", True, BLANCO)
                desc1 = self.fuente.render("El grupo descansa un momento. Recuperan 20% de HP y MP.", True, (180, 180, 180))
                desc2 = self.fuente.render("Todos los estados alterados se han disipado.", True, (180, 180, 180))
                desc3 = self.fuente.render("Gracias al combate los miembros del grupo han subido de nivel.", True, (180, 180, 180))
                click = self.fuente.render("(Haz clic para adentrarte mas en el bosque)", True, (100, 255, 100))
                
                cx = ANCHO // 2
                self.pantalla.blit(tit, (cx - tit.get_width()//2, ALTO // 2 - 80))
                self.pantalla.blit(desc1, (cx - desc1.get_width()//2, ALTO // 2 - 20))
                self.pantalla.blit(desc2, (cx - desc2.get_width()//2, ALTO // 2 + 10))
                self.pantalla.blit(desc3, (cx - desc3.get_width()//2, ALTO // 2 + 40))
                self.pantalla.blit(click, (cx - click.get_width()//2, ALTO // 2 + 100))
            else:
                # --- LÓGICA DE COMBATE E IA ---
                global BALDOSA_W, BALDOSA_H, OFFSET_X, OFFSET_Y
                escala_base = ALTO / 750

                # Modificador de escala: Si el mapa está abierto al 100%, reduce el tablero un 30%
                factor_encogimiento = 1.0 - (0.05 * self.mini_escala) - (0.05 * self.log_escala)
                
                BALDOSA_W = int(64 * escala_base * factor_encogimiento)
                BALDOSA_H = BALDOSA_W // 2

                # El eje X se desplaza a la izquierda por el mapa, y a la derecha por el log
                # Si ambos están abiertos, las fuerzas se equilibran y el mapa se queda centrado pero chiquito
                desplazamiento_x = (-0.15 * self.mini_escala) + (0.15 * self.log_escala)
                OFFSET_X = int((ANCHO // 2) * (1.0 + desplazamiento_x))
                
                # El eje Y baja un poco si cualquiera de las dos ventanas está abierta
                factor_y = 0.05 * self.mini_escala + 0.05 * self.log_escala
                OFFSET_Y = int((ALTO // 5) * (1.0 + factor_y))
                
                # Forzar a las unidades estáticas a actualizar su pixel con las coordenadas elásticas
                for u in self.unidades:
                    if not u.moviendose:
                        u.px, u.py = proyectar(u.x, u.y)

                if not getattr(self, 'en_pausa', False):

                    if self.estado == "CALCULAR_TURNO":
                        if not self.unidades: self.estado = "DERROTA"; continue
                        self.unidades.sort(key=lambda u: u.av_actual)
                        self.u_activa = self.unidades[0]
                        self.u_activa.ap = 2
                        # >>> NUEVO: LIMPIEZA DE IA <<<
                        self.u_activa.cola_acciones = []
                        self.u_activa.plan_completo = False
                        # =========================================================
                        # >>> NUEVO: DETONAR ÁREAS DE PELIGRO <<<
                        # =========================================================
                        if hasattr(self, 'zonas_peligro'):
                            # Buscamos si el personaje que va a jugar dejó zonas canalizándose
                            zonas_activas = [z for z in self.zonas_peligro if z['caster'] == self.u_activa]
                            for z in zonas_activas:
                                skill_detonada = z['skill'].copy()
                                skill_detonada['explotando'] = True # Bandera para saltarse la espera
                                
                                self.combat_log.append(f"¡El área de {skill_detonada['nombre']} ha estallado!")
                                
                                # Aplicamos el daño brutal y hacemos sonar la explosión
                                self.aplicar_efecto_habilidad(skill_detonada, z['centro'])
                                sfx_explosion = skill_detonada.get("sfx_detonacion", "sfx_magia")
                                self.reproducir_sfx(sfx_explosion)
                                
                                if skill_detonada["nombre"] == "Aniquilación":
                                    self.crear_animacion_estatica(
                                        coord_iso=z['centro'],
                                        frames_anim=["exp_1", "exp_2", "exp_3", "exp_4", "exp_5", "exp_6", "exp_7", "exp_8"], 
                                        tamano=BALDOSA_W * 5, # Tu tamaño colosal
                                        velocidad=0.25
                                    )
                                # Borramos la zona del suelo
                                self.zonas_peligro.remove(z)
                        # =========================================================
                        # >>> NUEVO: DISPARADOR DEL BANNER DE TURNO EN PANTALLA <<<
                        # =========================================================
                        self.turno_pantalla_msg = f"TURNO: {self.u_activa.nombre.upper()}"
                        self.turno_pantalla_timer = 50 # Dura 1.5 segundos (a 60 FPS)
                        # Azul para el jugador, Rojo oscuro para los enemigos
                        self.turno_pantalla_color = (100, 150, 255) if self.u_activa.equipo == 'aliado' else (255, 80, 80)

                        texto_centro = f" Turno de: {self.u_activa.nombre} "
        
                        factor = ALTO / 750.0
                        # Consolas es más esbelta, por lo que entran aprox 32 caracteres en los 220px del log
                        caracteres_totales_linea = max(22, int(32 * factor)) 
                        
                        espacio_guiones = caracteres_totales_linea - len(texto_centro)
                        
                        if espacio_guiones > 0:
                            guiones_por_lado = espacio_guiones // 2
                            guiones_por_lado = guiones_por_lado + 3
                            msg = f"{' ' * guiones_por_lado}{texto_centro}{'-' * guiones_por_lado}"
                        else:
                            msg = texto_centro.strip()
                        
                        self.combat_log.append(msg)


                        if self.u_activa.equipo == 'aliado':
                            # Casters: alta regeneración
                            if self.u_activa.nombre in ["Hechicera", "Sanadora","Soporte"]:
                                self.u_activa.mana = min(self.u_activa.mana_max, self.u_activa.mana + 10) 
                            # Melees, Cazadora y cualquier clase nueva que crees en el futuro: regeneración base
                            else:
                                self.u_activa.mana = min(self.u_activa.mana_max, self.u_activa.mana + 5)
                        self.estado = "MENU" if self.u_activa.equipo == 'aliado' else "IA"
                    
                    for u in self.unidades: u.actualizar(self)

                    if self.estado == "ANIMANDO" and not getattr(self.u_activa, 'moviendose', False) and not getattr(self.u_activa, 'anim_visual_activa', False):
                        if getattr(self, 'espera_ia', 0) > 0:
                            self.espera_ia -= 1
                             # Congelamos el estado en ANIMANDO medio segundo
                        else:
                            # 1. Los aliados gastan 1 AP automático por la acción de moverse
                            if self.u_activa.equipo == 'aliado' and getattr(self, 'acaba_de_moverse', False):
                                self.u_activa.ap -= 1
                                self.acaba_de_moverse = False # Apagamos bandera de movimiento
                            
                            # 2. Verificación universal de fin de turno
                            if self.u_activa.ap <= 0:
                                self.finalizar_turno()
                            else: 
                                self.estado = "MENU" if self.u_activa.equipo == 'aliado' else "IA"

                    if self.estado == "IA":
                        # >>> EL SWITCH INTELIGENTE (CORREGIDO) <<<
                        if getattr(self, 'usa_ia_llm', False):
                            self.procesar_ia_llm()
                        else:
                            self.procesar_ia_basica()

                # =========================================================
                # >>> NUEVO: LÓGICA DE ANIMACIÓN DE BALDOSAS (PULSO) <<<
                # =========================================================
                tiempo_pulso = pygame.time.get_ticks()
                # math.sin oscila entre -1 y 1. Lo multiplicamos por 50 y le sumamos 120.
                # >>> FIX DE RENDIMIENTO: Redondeamos a múltiplos de 10 <<<
                alpha_crudo = int(120 + (math.sin(tiempo_pulso * 0.004) * 50))
                alpha_dinamico = (alpha_crudo // 10) * 10  # Solo permite 70, 80, 90, 100...
                
                # Definimos los colores vivos usando nuestro nuevo Alpha
                VERDE_PULSO = (100, 255, 100, alpha_dinamico)
                ROJO_PULSO = (255, 100, 100, alpha_dinamico)
                MORADO_PULSO = (150, 100, 255, alpha_dinamico)
                PELIGRO_PULSO = (255, 60, 60, alpha_dinamico)

                # --- DIBUJO DEL MUNDO (TU CÓDIGO) ---

                self.pantalla.fill(NEGRO)
                radio_ext = 18
                for y in range(-radio_ext, CELDAS + radio_ext):
                    for x in range(-radio_ext, CELDAS + radio_ext): 
                        # >>> NUEVO: Preguntamos la textura de esta coordenada
                        textura = getattr(self, 'mapa_texturas', {}).get((x, y), "suelof1")
                        
                        self.dibujar_baldosa(x, y, asset_key=textura)
                
                # Calculamos el centro de las 4 casillas de las esquinas (Norte, Este, Sur, Oeste)
                p_norte = proyectar(0, 0)
                p_este = proyectar(CELDAS - 1, 0)
                p_sur = proyectar(CELDAS - 1, CELDAS - 1)
                p_oeste = proyectar(0, CELDAS - 1)
                
                # Empujamos esos centros hacia las puntas exteriores exactas del rombo
                esquinas_tablero = [
                    (p_norte[0], p_norte[1] - BALDOSA_H // 2),
                    (p_este[0] + BALDOSA_W // 2, p_este[1]),
                    (p_sur[0], p_sur[1] + BALDOSA_H // 2),
                    (p_oeste[0] - BALDOSA_W // 2, p_oeste[1])
                ]
                
                # Dibujamos la línea perimetral (Usamos un casi-negro para que se vea integrado)
                grosor_linea = max(3, int(4 * (ALTO / 750.0))) # Crece si pones pantalla completa
                s_borde = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
                
                # Color (R, G, B, Transparencia) -> (150, 150, 150, 120) es un gris medio translúcido
                pygame.draw.polygon(s_borde, (150, 150, 150, 120), esquinas_tablero, grosor_linea)
                self.pantalla.blit(s_borde, (0, 0))
                # =========================================================
                # >>> NUEVO: DIBUJAR LAS ZONAS DE PELIGRO <<<
                # =========================================================
                if hasattr(self, 'zonas_peligro'):
                    # 1. Limpieza automática (Si logras matar al jefe, su magia desaparece)
                    self.zonas_peligro = [z for z in self.zonas_peligro if z['caster'] in self.unidades]
                    
                    # 2. Dibujado de las casillas en rojo traslúcido
                    for z in self.zonas_peligro:
                        cx, cy = z['centro']
                        r = z['radio']
                        for ay in range(cy - r, cy + r + 1):
                            for ax in range(cx - r, cx + r + 1):
                                if 0 <= ax < CELDAS and 0 <= ay < CELDAS:
                                    # Pintamos el suelo de rojo (255, 60, 60 con 120 de Alpha)
                                    self.dibujar_baldosa(ax, ay, PELIGRO_PULSO)
                # =========================================================
                # CAPA 1 y 2: MUROS, ANILLOS Y PERSONAJES
                # =========================================================
                elementos = [{'tipo':'obs','x':o[0],'y':o[1]} for o in self.obstaculos] + [{'tipo':'u','obj':u} for u in self.unidades]
                elementos.sort(key=lambda e: (e['obj'].x + e['obj'].y) if e['tipo']=='u' else (e['x']+e['y']))
                for e in elementos:
                    if e['tipo'] == 'obs': 
                        # >>> NUEVO: ¿Esta coordenada tiene asignado un asset de bioma?
                        textura_especial = getattr(self, 'decoraciones_obs', {}).get((e['x'], e['y']))
                        
                        if textura_especial:
                            # >>> AQUÍ USAMOS TU NUEVA FUNCIÓN ESPECIALIZADA <<<
                            self.dibujar_decoracion(e['x'], e['y'], asset_key=textura_especial)
                        else:
                            self.dibujar_muro_solido(e['x'], e['y'])
                    else:
                        if e['obj'] == self.u_activa:
                            u_act = e['obj']
                            
                            # >>> ESCALADO MATEMÁTICO DINÁMICO <<<
                            escala_mundo = (ALTO / 750.0) * (1.0 - (0.05 * self.mini_escala) - (0.05 * self.log_escala))
                            
                            # 1. El anillo en el suelo se queda aquí abajo
                            ancho_anillo = int(50 * escala_mundo)
                            alto_anillo = int(25 * escala_mundo)
                            grosor_anillo = max(1, int(3 * escala_mundo))
                            offset_anillo = int(5 * escala_mundo)
                            
                            rect_anillo = pygame.Rect(
                                u_act.px - (ancho_anillo // 2), 
                                u_act.py - (alto_anillo // 2) + offset_anillo, 
                                ancho_anillo, 
                                alto_anillo
                            )
                            pygame.draw.ellipse(self.pantalla, AMARILLO, rect_anillo, grosor_anillo) 
                            
                        # Dibujamos al personaje finalmente
                        e['obj'].dibujar(self.pantalla, self)
                        
                # =========================================================
                # CAPA 3: BARRAS DE VIDA Y HUD ENEMIGO
                # =========================================================
                for u in self.unidades:
                    if u.equipo == 'enemigo' and u.hp > 0:
                        self.dibujar_hud_enemigo_overhead(u)

                # =========================================================
                # CAPA 4 (ARRIBA DEL TODO): LA FLECHA ANIMADA REACTIVA
                # =========================================================
                if self.u_activa:
                    u_act = self.u_activa
                    escala_mundo = (ALTO / 750.0) * (1.0 - (0.05 * self.mini_escala) - (0.05 * self.log_escala))
                    
                    tiempo = pygame.time.get_ticks()
                    rebote = math.sin(tiempo * 0.005) * (6 * escala_mundo) 
                    
                    flecha_w = max(2, int(24 * escala_mundo))
                    flecha_h = max(2, int(20 * escala_mundo))
                    
                    surf_flecha = pygame.Surface((flecha_w, flecha_h), pygame.SRCALPHA)
                    pts_flecha = [(0, 0), (flecha_w, 0), (flecha_w // 2, flecha_h)]
                    pygame.draw.polygon(surf_flecha, (255, 215, 0, 180), pts_flecha)
                    
                    altura_base = int(110 * escala_mundo) if u_act.equipo == 'enemigo' else int(80 * escala_mundo)
                    pos_y = u_act.py - altura_base + rebote
                    
                    self.pantalla.blit(surf_flecha, (u_act.px - flecha_w // 2, pos_y))

                # --- Dentro de ejecutar(), en la sección de dibujo del mundo ---

                if self.estado == "SELECCIONANDO_OBJETIVO_HABILIDAD":
                    gx, gy = self.hover_pos
                    if 0 <= gx < CELDAS and 0 <= gy < CELDAS:
                        skill = self.habilidad_seleccionada
                        # Calculamos la distancia de Chebyshev entre el lanzador y el centro del hechizo
                        distancia = max(abs(self.u_activa.x - gx), abs(self.u_activa.y - gy))
                        
                        # 1. Determinar color del centro (Rango de lanzamiento)
                        en_rango = distancia <= skill["rng"]
                        color_centro = VERDE_PULSO if en_rango else ROJO_PULSO
                        self.dibujar_baldosa(gx, gy, color_centro)

                        # 2. Dibujar el Área de Efecto (AoE) si el hechizo es de ese tipo
                        radio_aoe = skill.get("rng_aoe", 0)
                        
                        # >>> NUEVO: Dibuja el área si es tipo aoe O si tiene radio > 0
                        if (skill["tipo"] == "aoe" or radio_aoe > 0) and en_rango:
                            radio_real = max(1, radio_aoe) # Si olvidaste poner rng_aoe, por defecto es 1
                            for ay in range(gy - radio_real, gy + radio_real + 1):
                                for ax in range(gx - radio_real, gx + radio_real + 1):
                                    if 0 <= ax < CELDAS and 0 <= ay < CELDAS:
                                        if (ax, ay) != (gx, gy):
                                            self.dibujar_baldosa(ax, ay, VERDE_PULSO)

                if self.estado in ["MOVER", "SELECCIONANDO_OBJETIVO"]:
                    gx, gy = self.hover_pos
                    if 0 <= gx < CELDAS and 0 <= gy < CELDAS:
                        color_hover = ROJO_PULSO # Por defecto rojo (fuera de rango)

                        if self.u_activa and self.u_activa.equipo == 'aliado':
                            # --- SI ESTAMOS MOVIENDO ---
                            if self.estado == "MOVER":
                                ocupados = self.obstaculos | {(u.x, u.y) for u in self.unidades if u != self.u_activa}
                                ruta = a_estrella((self.u_activa.x, self.u_activa.y), (gx, gy), ocupados)
                                # Si hay ruta y es menor o igual al movimiento, iluminar verde
                                if ruta and len(ruta) <= self.u_activa.mov:
                                    color_hover = VERDE_PULSO
                            
                            # --- SI ESTAMOS ATACANDO ---
                            elif self.estado == "SELECCIONANDO_OBJETIVO":
                                # Creamos un objeto temporal para usar la función esta_en_rango
                                # O simplemente calculamos la distancia de Chebyshev
                                dist = max(abs(self.u_activa.x - gx), abs(self.u_activa.y - gy))
                                if dist <= self.u_activa.rng:
                                    color_hover = VERDE_PULSO

                        # Dibujar la baldosa iluminada encima de la base
                        self.dibujar_baldosa(gx, gy, color_hover)

                self.procesar_efectos_visuales()
                # --- INTERFAZ ---
                if self.unidades: # Fix para el error de línea de tiempo
                    self.dibujar_linea_tiempo()
                factor = ALTO / 750.0

                # Recorremos la lista al revés para poder eliminar los que mueren sin romper el bucle
                for tf in self.textos_flotantes[:]:
                    if not getattr(self, 'en_pausa', False):
                        tf.actualizar()
                    tf.dibujar(self.pantalla, factor)
                    
                    # Si el texto ya cumplió su tiempo de vida, lo borramos de la memoria
                    if tf.vida <= 0:
                        self.textos_flotantes.remove(tf)
                self.dibujar_hud_aliado()
                self.dibujar_minimapa()
                self.dibujar_combat_log()
                

                
                if self.estado in ["MENU", "MENU_HABILIDADES", "MOVER", "SELECCIONANDO_OBJETIVO","SELECCIONANDO_OBJETIVO_HABILIDAD"]:
                    self.dibujar_menu_acciones()
                    
                
                # --- SECCIÓN DE DIBUJO (Al final de ejecutar) ---
                
                # ¡ESTO ES LO QUE TE FALTA!
                if self.estado == "MENU_HABILIDADES":
                    self.dibujar_menu_habilidades()

                if self.estado not in ["MENU_PRINCIPAL", "CONFIGURACIONES", "CONFIG_PANTALLA", "CONFIG_AUDIO", "COMO_JUGAR", "VICTORIA", "DERROTA"]:
                    # COMPROBAR FIN
                    ali = [u for u in self.unidades if u.equipo == 'aliado']
                    ene = [u for u in self.unidades if u.equipo == 'enemigo']
                    
                    # 1. Si uno de los bandos es aniquilado, entramos al "Limbo"
                    if (not ali or not ene) and self.estado != "FIN_PARTIDA_ANIM":
                        self.estado = "FIN_PARTIDA_ANIM" # Estado de pausa dramática
                        self.delay_fin_juego = 90 # 1.5 segundos (a 60 FPS) para saborear la victoria/derrota
                        
                    # 2. Si estamos en el Limbo, solo contamos el tiempo hacia atrás
                    if self.estado == "FIN_PARTIDA_ANIM":
                        self.delay_fin_juego -= 1
                        
                        # Cuando el temporizador llega a 0, lanzamos la pantalla final
                        if self.delay_fin_juego <= 0:
                            if not ali: 
                                self.estado = "DERROTA"
                            elif not ene: 
                                # Si vencimos al muñeco de prueba, volvemos directamente al menú
                                if getattr(self, 'es_tutorial', False):
                                    self.es_tutorial = False
                                    self.estado = "MENU_PRINCIPAL"
                                    self.cambiar_musica("tema_menu.ogg")
                                    self.unidades.clear()
                                else:
                                    self.estado = "VICTORIA"
                            
                            # Limpieza absoluta de seguridad para que la próxima partida arranque limpia
                            self.textos_flotantes.clear()

                if self.estado in ["SELECCIONANDO_OBJETIVO", "SELECCIONANDO_OBJETIVO_HABILIDAD"] and hasattr(self, 'hover_pos') and self.hover_pos:
                    hx, hy = self.hover_pos
                    
                    # Buscamos si hay alguna unidad parada exactamente en esa casilla
                    objetivo_hover = next((u for u in self.unidades if u.x == hx and u.y == hy), None)
                    
                    if objetivo_hover:
                        mx, my = pygame.mouse.get_pos()
                        factor = ALTO / 750.0
                        
                        # Preparamos las fuentes dinámicas
                        fuente_obj = pygame.font.Font(self.ruta_fuente_bold, max(12, int(16 * factor)))
                        fuente_hp = pygame.font.Font(self.ruta_fuente_reg, max(10, int(14 * factor)))
                        
                        # Textos que irán dentro de la etiqueta
                        txt_nom = fuente_obj.render(f"OBJETIVO: {objetivo_hover.nombre}", True, BLANCO)
                        txt_hp = fuente_hp.render(f"HP: {int(objetivo_hover.hp)} / {int(objetivo_hover.max_hp)}", True, (200, 200, 200))
                        
                        # Calculamos el tamaño del rectangulito según el largo del nombre
                        ancho_caja = max(txt_nom.get_width(), txt_hp.get_width()) + int(20 * factor)
                        alto_caja = txt_nom.get_height() + txt_hp.get_height() + int(15 * factor)
                        
                        # Lo pegamos un poquito a la derecha y abajo de la punta del cursor
                        cx, cy = mx + int(15 * factor), my + int(15 * factor)
                        
                        # SISTEMA ANTI-DESBORDE: Si la etiqueta se va a salir de la pantalla, la empujamos al lado contrario
                        if cx + ancho_caja > ANCHO: cx = mx - ancho_caja - int(10 * factor)
                        if cy + alto_caja > ALTO: cy = my - alto_caja - int(10 * factor)
                        
                        # Código de colores clásico: Verde aliado, Rojo enemigo
                        color_borde = (50, 255, 50) if objetivo_hover.equipo == "aliado" else (255, 50, 50)
                        
                        # Dibujamos el fondo semitransparente para que no bloquee totalmente la vista
                        surf_tooltip = pygame.Surface((ancho_caja, alto_caja), pygame.SRCALPHA)
                        pygame.draw.rect(surf_tooltip, (20, 20, 25, 230), (0, 0, ancho_caja, alto_caja), border_radius=5)
                        pygame.draw.rect(surf_tooltip, color_borde, (0, 0, ancho_caja, alto_caja), 2, border_radius=5)
                        
                        # Pegamos los textos adentro
                        surf_tooltip.blit(txt_nom, (int(10 * factor), int(8 * factor)))
                        surf_tooltip.blit(txt_hp, (int(10 * factor), txt_nom.get_height() + int(10 * factor)))
                        
                        # Finalmente, pegamos el Tooltip armado en la pantalla principal
                        self.pantalla.blit(surf_tooltip, (cx, cy))

            # Dibujar el botón superior
                
                self.dibujar_mensajes_pantalla()
                self.dibujar_caja_tutorial()
                self.dibujar_detalles_unidad()
                self.dibujar_detalles_enemigo()
                self.dibujar_menu_pausa()
            # =========================================================
            # >>> GESTOR GLOBAL DE CURSOR <<<
            # =========================================================
            if getattr(self, 'cursor_pide_mano', False):
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
                self.cursor_es_mano = True  # <<< NUEVO: El motor recuerda que es una mano
            else:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                self.cursor_es_mano = False # <<< NUEVO: El motor recuerda que es flecha normal
                
            # Bajamos la bandera para que en el siguiente frame se evalúe de nuevo desde cero
            self.cursor_pide_mano = False

            pygame.display.flip()
            self.reloj.tick(FPS)
            

if __name__ == "__main__":
    TicTocoTactics().ejecutar()