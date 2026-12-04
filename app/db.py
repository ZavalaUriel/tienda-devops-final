"""Repositorio de productos sobre SQLite."""

import sqlite3
import threading

PRODUCTOS_INICIALES = [
    ("Teclado mecanico", 899.0, 15),
    ("Mouse inalambrico", 349.5, 40),
    ("Monitor 24 pulgadas", 2799.0, 8),
    ("Audifonos", 599.0, 25),
]


class Repositorio:
    def __init__(self, ruta: str = ":memory:"):
        self._conexion = sqlite3.connect(ruta, check_same_thread=False)
        self._conexion.row_factory = sqlite3.Row
        self._candado = threading.Lock()
        self._crear_tabla()

    def _crear_tabla(self) -> None:
        with self._candado, self._conexion:
            self._conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS productos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL UNIQUE,
                    precio REAL NOT NULL CHECK (precio >= 0),
                    stock INTEGER NOT NULL CHECK (stock >= 0)
                )
                """
            )

    def sembrar(self) -> None:
        with self._candado, self._conexion:
            self._conexion.executemany(
                "INSERT OR IGNORE INTO productos (nombre, precio, stock) VALUES (?, ?, ?)",
                PRODUCTOS_INICIALES,
            )

    def listar(self) -> list[dict]:
        with self._candado:
            filas = self._conexion.execute("SELECT * FROM productos ORDER BY id").fetchall()
        return [dict(fila) for fila in filas]

    def obtener(self, producto_id: int) -> dict | None:
        with self._candado:
            fila = self._conexion.execute(
                "SELECT * FROM productos WHERE id = ?", (producto_id,)
            ).fetchone()
        return dict(fila) if fila else None

    def crear(self, nombre: str, precio: float, stock: int) -> dict:
        with self._candado, self._conexion:
            cursor = self._conexion.execute(
                "INSERT INTO productos (nombre, precio, stock) VALUES (?, ?, ?)",
                (nombre, precio, stock),
            )
            nuevo_id = cursor.lastrowid
        return {"id": nuevo_id, "nombre": nombre, "precio": precio, "stock": stock}

    def esta_viva(self) -> bool:
        with self._candado:
            return self._conexion.execute("SELECT 1").fetchone()[0] == 1
