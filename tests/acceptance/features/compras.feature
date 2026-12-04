# language: es
Característica: Consultar precios y productos en la tienda
  Como cliente de la tienda
  Quiero conocer el precio final de lo que compro
  Para saber cuánto voy a pagar con IVA incluido

  Escenario: Precio con descuento e IVA
    Dado que un artículo cuesta 200 pesos
    Cuando pido el precio con 25 por ciento de descuento
    Entonces la respuesta es exitosa
    Y el total con IVA es 174.0 pesos

  Escenario: Descuento imposible
    Dado que un artículo cuesta 200 pesos
    Cuando pido el precio con 150 por ciento de descuento
    Entonces la tienda rechaza la petición con el mensaje "Descuento invalido"

  Escenario: Ver el catálogo
    Cuando consulto el catálogo de productos
    Entonces veo al menos 4 productos
    Y cada producto tiene nombre, precio y stock

  Escenario: Comprar un producto del catálogo con cupón
    Cuando consulto el precio del producto 1 con el cupón "UTL20"
    Entonces la respuesta es exitosa
    Y el total con IVA es 834.27 pesos
