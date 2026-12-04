"""Reglas de negocio de precios. No dependen de FastAPI ni de la base de datos."""

IVA = 0.16

# v1.1.0: cupones de descuento
CUPONES = {
    "BIENVENIDA10": 10,
    "UTL20": 20,
}


def calcular_precio(precio: float, descuento: float) -> float:
    if precio < 0:
        raise ValueError("Precio invalido")
    if not 0 <= descuento <= 100:
        raise ValueError("Descuento invalido")
    return precio * (1 - descuento / 100)


def calcular_iva(precio: float) -> float:
    return precio * (1 + IVA)


def descuento_de_cupon(cupon: str | None) -> float:
    """Porcentaje que da un cupon. Sin cupon no hay descuento."""
    if not cupon:
        return 0
    codigo = cupon.strip().upper()
    if codigo not in CUPONES:
        raise ValueError("Cupon invalido")
    return CUPONES[codigo]


def total(precio: float, descuento: float) -> dict:
    """El IVA se calcula despues del descuento (ver BUG-3 en tests/regression)."""
    subtotal = calcular_precio(precio, descuento)
    return {
        "precio": precio,
        "descuento": descuento,
        "subtotal": round(subtotal, 2),
        "total_con_iva": round(calcular_iva(subtotal), 2),
    }
