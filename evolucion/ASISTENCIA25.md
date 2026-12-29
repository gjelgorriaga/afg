# Asistencia · qa_asistencia.py

| N.º | Problema | Corrección | Control defensivo | Evidencia | Aprendizaje |
|---|---|---|---|---|---|
| 17 | Consultar precios cargaba datos de cuenta. | Resultados con nombre, precio y stock desde catálogo público. | Lista de campos permitidos y solicitud sin credenciales. | 20 productos sin cookies, costos ni pedidos. | Separar datos de sesión y consulta. |
| 18 | El chat repetía datos personales. | Mostrar un aviso antes de imprimirlos. | Filtro local limitado a patrones comunes. | Correo, clave de prueba y secuencia numérica sin eco ni petición. | No asumir que cubre todo secreto. |
| 19 | Presupuesto en dólares ambiguo. | Pedir pesos uruguayos. | No convertir ni aplicar un límite en moneda equivocada. | USD 2000 sin solicitud. | Explicitar la moneda. |
| 20 | Se podían interpretar importes parciales. | Dar ejemplo de monto entero. | Rechazar fracciones antes de consultar. | 1.490,50 produce aviso sin petición. | Validar separadores. |
| 21 | Un rubro podía confundirse con una acción de cuenta. | Botones de categoría específicos. | Coincidencia exacta, sin interpretar comandos. | Rubro Mis pedidos muestra un jarrón y no abre pedidos. | Separar datos y acciones. |
| 22 | Un resultado guardaba el precio anterior. | Marcarlo inactivo y mostrar una tarjeta nueva. | Releer catálogo al abrir. | Precio actualizado a 1.550 y agotado. | Verificar antes de abrir la ficha. |
| 23 | La ficha agotada mantenía el importe viejo. | Renovar precio también sin unidades. | Seguir bloqueando compras. | Precio 1.620 y botón deshabilitado. | Precio y disponibilidad son independientes. |
| 24 | La ficha archivada seguía mostrando un precio. | Mostrar artículo retirado. | El catálogo público excluye archivados. | No hay tarjeta ni compra habilitada. | Distinguir retiro y agotamiento. |
| 25 | Una interrupción dejaba al comprador sin salida. | Reintentar manualmente tras error y limitar la espera. | Solo lectura, sin reenviar compras. | Corte local, recuperación de Lámpara Alba y carrito vacío. | No repetir transacciones automáticamente. |
