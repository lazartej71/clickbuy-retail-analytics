# Hallazgos preliminares del EDA — Click&Buy Latam

Hito 2: Análisis Exploratorio, Estadística Descriptiva y Diagnóstico. Fuente:
`data/processed/ecommerce_retail_limpio.csv` (2000 transacciones; 1974 ventas
y 26 reversiones con cantidad −1). Detalle y gráficos en `notebooks/03_eda.ipynb`.

Ingreso neto realizado (entregado + reversiones): **USD 473.083**. Ventas registradas
en todos los estados: USD 575.004.

## 1. La categoría define el ticket; Electrónica sostiene el negocio

Electrónica genera el **49,1 % del ingreso** con solo el
20,9 % de las transacciones (ticket medio USD 685, contra
USD 69 en Belleza). La categoría explica el **48 % de la
varianza del ticket** (η² = 0,48; p = 0,0005, prueba de permutación).
**Impacto:** el ingreso depende de pocas líneas de alto valor. Una caída de stock o de precio en
Electrónica afecta casi la mitad de la facturación.

## 2. Canal de venta y método de pago no mueven el ticket promedio

El ticket medio por canal va de USD 283 a USD 296 (η² = 0,0003;
p = 0,73), y por método de pago de USD 278 a USD 318
(η² = 0,0026; p = 0,16). No hay evidencia estadística de diferencias.
**Impacto:** empujar a los clientes hacia un canal o medio de pago no subiría el ticket. Esas
decisiones deberían basarse en costos (comisiones del marketplace, aranceles de tarjeta) y no en el monto por pedido.

## 3. Los descuentos ceden margen sin aumentar las unidades

Se otorgaron USD 59.063 en descuentos (9,3 % de la venta bruta).
La correlación entre descuento y cantidad es prácticamente nula (r = 0,047): las
unidades medias pasan de 1,53 sin descuento a 1,64 con 20 %.
El ticket cae a medida que sube el descuento (r = -0,092).
**Impacto:** en estos datos, el descuento no se traduce en más volumen. Conviene revisar la
política de descuentos generalizados.

## 4. Cancelaciones y devoluciones: 8,8 % de los pedidos y USD 48.160

173 pedidos cancelados o devueltos equivalen al **8,4 % del valor vendido**.
Hogar tiene la tasa más alta (11,6 %) y Deportes
la más baja (6,9 %). La diferencia entre categorías es estadísticamente
significativa pero de magnitud débil (V de Cramér = 0,065; p = 0,02).
**Impacto:** conviene priorizar Hogar, la categoría con más pérdida. Aun así, todas las
categorías pierden entre 7 y 12 %, así que la mayor parte del problema está en procesos comunes:
logística, descripción de productos y confirmación del pedido.

## 5. Reversiones registradas como "Entregado"

Hay 26 transacciones con cantidad −1 por USD -5.735, y
23 de ellas figuran como "Entregado". Una reversión no debería tener ese estado.
**Impacto:** si no se separan, el ingreso por estado queda mal medido. Se recomienda un estado propio
("Reintegro") en el sistema de origen.

## Correlación no implica causalidad

Los datos son observacionales: los descuentos, canales y medios de pago no se asignaron al azar.
Las asociaciones describen patrones, pero no prueban que una variable cause la otra.

- La relación precio–monto (r = 0,70) y cantidad–monto (r = 0,54)
  es **mecánica**: el monto se calcula a partir de ellos.
- La ausencia de relación entre descuento y cantidad no demuestra que los descuentos sean inútiles.
  Podrían atraer clientes que de otro modo no comprarían, algo que este dataset no registra.
- Para medir efectos causales haría falta un experimento (por ejemplo, un test A/B de descuentos).
