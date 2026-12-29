# AFG · Control de calidad R040

Se ejecutaron 80 casos defensivos con clientes de prueba de Flask y bases SQLite descartables. Cada caso crea su propia tienda, fija las condiciones, ejecuta la operación y comprueba el resultado. El lote pasó en 60,24 segundos. Se repitieron los casos 67 a 76 después de cambiar las consultas de preparación a literales para cumplir la misma política que la aplicación. Pasaron los diez. Las repeticiones no suman casos.

También pasaron 14 pruebas de test_afg y diez recorridos con Chromium (qa_info, navegador, operaciones, asistente, estados, interaccion, recorridos, catalogo, visual y fichas). qa_sql.py verificó 46 consultas parametrizadas y 11 fijas en la aplicación. La política detectó y obligó a corregir una selección de sentencias en la preparación de datos de prueba.

## Lecciones para la próxima revisión

| Hallazgo o decisión preventiva | Cambio | Regresión que se conserva |
|---|---|---|
| El chat quedaba visible en paneles de información por un selector inválido. | Separar las condiciones y comprobar el teclado. | qa_info.py en cinco anchos. |
| El editor limitaba el nombre a 60 y la descripción a 500, por debajo de los topes del servidor. | Alinear los máximos a 100 y 1.200. | Validar texto en servidor. Revisar por separado caracteres que ocupan dos unidades UTF-16. |
| Había campos económicos adicionales que se ignoraban. | Rechazar campos ajenos al contrato y validar precio y cantidad al reservar. | 17–28 y 67–76. |
| El tiempo esperando la base podía dejar desactualizado el reloj de la operación. | Volver a tomar la hora tras obtener el bloqueo y devolver 503 si la base está ocupada. | 77 comprueba la respuesta y el reintento. Pendiente medir el vencimiento durante una espera real. |
| Una simulación podía confundirse con un despacho real. | Mensaje visible, acciones identificadas y autorización física siempre falsa. | 55–66 y 79. No integrar con logística. |

Las pruebas cubren fallas controladas, incluidas una base ocupada simulada y una escritura interrumpida. No se generó tráfico de saturación ni se evaluó infraestructura de producción. El lote no representa 80 auditorías humanas independientes ni una certificación. La comprobación de SQL es estática. Ver CAMPOS.md y SEGURIDAD.md para alcance y pendientes.

## Resultados individuales

| N.º | Caso | Resultado |
|---:|---|---|
| 1 | Carrito · rechazar quantity de tipo int (-1) | OK |
| 2 | Carrito · rechazar quantity de tipo int (100) | OK |
| 3 | Carrito · rechazar quantity de tipo float (1.5) | OK |
| 4 | Carrito · rechazar quantity de tipo bool (True) | OK |
| 5 | Carrito · rechazar quantity de tipo NoneType (None) | OK |
| 6 | Carrito · rechazar quantity de tipo str (1) | OK |
| 7 | Carrito · rechazar quantity de tipo list ([]) | OK |
| 8 | Carrito · rechazar quantity de tipo dict ({}) | OK |
| 9 | Carrito · rechazar product_id de tipo int (0) | OK |
| 10 | Carrito · rechazar product_id de tipo int (-1) | OK |
| 11 | Carrito · rechazar product_id de tipo int (10000001) | OK |
| 12 | Carrito · rechazar product_id de tipo float (1.5) | OK |
| 13 | Carrito · rechazar product_id de tipo bool (False) | OK |
| 14 | Carrito · rechazar product_id de tipo NoneType (None) | OK |
| 15 | Carrito · rechazar product_id de tipo str (1) | OK |
| 16 | Carrito · rechazar product_id de tipo list ([]) | OK |
| 17 | Importes · cart solo admite sus campos, excluye price | OK |
| 18 | Importes · cart solo admite sus campos, excluye total | OK |
| 19 | Importes · cart solo admite sus campos, excluye discount | OK |
| 20 | Importes · cart solo admite sus campos, excluye cost | OK |
| 21 | Importes · checkout solo admite sus campos, excluye price | OK |
| 22 | Importes · checkout solo admite sus campos, excluye total | OK |
| 23 | Importes · checkout solo admite sus campos, excluye discount | OK |
| 24 | Importes · checkout solo admite sus campos, excluye cost | OK |
| 25 | Importes · pay solo admite sus campos, excluye price | OK |
| 26 | Importes · pay solo admite sus campos, excluye total | OK |
| 27 | Importes · pay solo admite sus campos, excluye discount | OK |
| 28 | Importes · pay solo admite sus campos, excluye cost | OK |
| 29 | Permisos · visitante sin acceso a admin/products | OK |
| 30 | Permisos · visitante sin acceso a admin/reorder | OK |
| 31 | Permisos · visitante sin acceso a admin/orders/1 | OK |
| 32 | Permisos · visitante sin acceso a admin/products/1/image | OK |
| 33 | Permisos · cliente sin acceso a admin/products | OK |
| 34 | Permisos · cliente sin acceso a admin/reorder | OK |
| 35 | Permisos · cliente sin acceso a admin/orders/1 | OK |
| 36 | Permisos · cliente sin acceso a admin/products/1/image | OK |
| 37 | Catálogo · name rechaza ' ' | OK |
| 38 | Catálogo · name rechaza None | OK |
| 39 | Catálogo · name rechaza 101 caracteres | OK |
| 40 | Catálogo · category rechaza ' ' | OK |
| 41 | Catálogo · category rechaza False | OK |
| 42 | Catálogo · category rechaza 61 caracteres | OK |
| 43 | Catálogo · description rechaza 1 | OK |
| 44 | Catálogo · description rechaza 1201 caracteres | OK |
| 45 | Catálogo · price rechaza 0 | OK |
| 46 | Catálogo · price rechaza -1 | OK |
| 47 | Catálogo · price rechaza False | OK |
| 48 | Catálogo · price rechaza 0.5 | OK |
| 49 | Catálogo · cost rechaza -1 | OK |
| 50 | Catálogo · cost rechaza '10' | OK |
| 51 | Catálogo · stock rechaza -1 | OK |
| 52 | Catálogo · stock rechaza True | OK |
| 53 | Catálogo · active rechaza 1 | OK |
| 54 | Catálogo · active rechaza 'sí' | OK |
| 55 | Pedidos · bloquear transición reserved a shipped | OK |
| 56 | Pedidos · bloquear transición reserved a delivered | OK |
| 57 | Pedidos · bloquear transición paid a pay | OK |
| 58 | Pedidos · bloquear transición paid a cancel | OK |
| 59 | Pedidos · bloquear transición paid a delivered | OK |
| 60 | Pedidos · bloquear transición cancelled a pay | OK |
| 61 | Pedidos · bloquear transición cancelled a cancel | OK |
| 62 | Pedidos · bloquear transición cancelled a shipped | OK |
| 63 | Pedidos · bloquear transición shipped a shipped | OK |
| 64 | Pedidos · bloquear transición shipped a pay | OK |
| 65 | Pedidos · bloquear transición delivered a shipped | OK |
| 66 | Pedidos · bloquear transición delivered a delivered | OK |
| 67 | Atomicidad · revertir ambas líneas si price vale 0 en la segunda | OK |
| 68 | Atomicidad · revertir ambas líneas si price vale -1 en la segunda | OK |
| 69 | Atomicidad · revertir ambas líneas si price vale None en la segunda | OK |
| 70 | Atomicidad · revertir ambas líneas si price vale 0.5 en la segunda | OK |
| 71 | Atomicidad · revertir ambas líneas si stock vale 0 en la segunda | OK |
| 72 | Atomicidad · revertir ambas líneas si active vale 0 en la segunda | OK |
| 73 | Atomicidad · revertir ambas líneas si quantity vale 0 en la segunda | OK |
| 74 | Atomicidad · revertir ambas líneas si quantity vale -1 en la segunda | OK |
| 75 | Atomicidad · revertir ambas líneas si quantity vale 100 en la segunda | OK |
| 76 | Atomicidad · revertir ambas líneas si quantity vale 0.5 en la segunda | OK |
| 77 | Recuperación · base ocupada, respuesta temporal y reintento único | OK |
| 78 | Recuperación · interrupción al guardar el pedido y reintento sin duplicados | OK |
| 79 | Importes · dos unidades se calculan con el precio vigente del servidor | OK |
| 80 | Reserva · doble confirmación conserva exactamente un pedido | OK |
