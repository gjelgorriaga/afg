# AFG Decoraciones · Campos y acceso a datos

Revisión local de `server.py`, `static/index.html`, `static/store.js`, `static/admin.js` y `static/chat.js`. Se siguió el recorrido de los campos desde la interfaz hasta su visualización o almacenamiento. El control automático cubre la construcción de consultas. El inventario de interfaz se revisó por lectura del código.

## Recorrido de entradas

| Entrada | Destino | Controles y límites observados |
|---|---|---|
| Correo de registro e ingreso | `/api/register` y `/api/login` → `authenticate` → `users.email` | El servidor recorta espacios, pasa a minúsculas y comprueba formato y máximo de 254 caracteres. Usa parámetros y unicidad en SQLite. La validación de formato no acredita titularidad. El administrador ve correos asociados a pedidos. |
| Contraseña de cliente y de administrador | Mismos formularios → validación o comparación con el valor derivado en `users.password` | El servidor exige 12 a 128 caracteres y usa scrypt. La interfaz administrativa vacía contraseña y código tras un error. El primer arranque guarda el valor derivado de la contraseña administrativa en `instance/admin.json` junto con la semilla del autenticador. Proteger y separar esa semilla antes del despliegue. |
| Código temporal del administrador | `/api/login` → `code_counter` → `users.last_otp` | Seis dígitos, ventana actual o anterior y contador creciente. Se persiste el contador aceptado. Registro e ingreso comparten un máximo de 20 intentos por dirección de red en cinco minutos. |
| Nombre, categoría y descripción | Editor → `/api/admin/products` → `save_product` → `products` | Formulario y servidor usan topes de 100, 60 y 1.200 respectivamente. Nombre y categoría obligatorios tras recortar espacios. El servidor admite descripción vacía. Parámetros con nombre. Al reservar, el nombre queda copiado en el detalle histórico de `orders.items`. |
| Medidas, materiales y cuidados | Editor → specifications → ficha pública | Opcionales, máximos de 160, 300 y 600 caracteres. Se validan en servidor, se guardan mediante parámetros y se presentan como texto. |
| Precio, costo, stock y publicación | Mismo editor y ruta → `products` | Enteros hasta 10.000.000, precio mínimo 1, costo y stock mínimos 0. Publicación booleana. Al editar, la interfaz manda `expected_stock` para detectar cambios simultáneos. El servidor solo lo comprueba si lo recibe. |
| Foto y nombre original | Selector o arrastre → `/api/admin/products/{id}/image` → `images.data` y `products.image` | El nombre se muestra como texto. El servidor genera el identificador. Acepta JPEG, PNG y WebP fijos hasta 16 megapíxeles, recodifica a JPEG y ajusta a 1.600 × 1.600 como máximo. El límite de 5 MiB incluye la solicitud completa. |
| Búsqueda pública, categoría y orden | Filtro en `store.js` | Hasta 254 caracteres en el campo de búsqueda. Se procesa en el navegador. Al abrir la ficha pueden quedar filtros en el historial local. Los favoritos guardan identificadores en almacenamiento local. |
| Búsqueda de inventario, visibilidad y período | Filtros en `admin.js` | Búsqueda por nombre sin límite explícito de longitud en el control. Filtra datos ya recibidos y no crea consultas SQL. El CSV de ventas contiene identificador, fecha, estado y total. |
| Consulta al asistente | `chat.js` → reglas y coincidencias locales | Campo de hasta 180 caracteres. Mensajes en la interfaz. Para verificar el catálogo solicita `GET /api/catalog` sin transmitir la frase. La consulta omite credenciales y devuelve solo campos públicos. Evitar datos privados en la consulta. |
| Cantidad, identificadores y estados | Carrito, pedidos, reordenamiento y fotos → `mutate`, `checkout` y `media` | Cantidad de 0 a 99, con 0 para quitar. La reserva consulta precios y disponibilidad en el servidor. Los estados de despacho tienen transiciones permitidas. Reordenar requiere todos los identificadores una sola vez. El acceso a fotos archivadas requiere sesión administrativa vigente. |

## Controles comunes

El servidor aplica `valid_text` a la contraseña de registro o ingreso web y a los tres textos del producto. Exige cadenas y rechaza el carácter nulo y los sustitutos Unicode aislados. Los cambios desde la interfaz envían el token de sesión de protección contra solicitudes falsificadas. El servidor verifica el token, comprueba el origen cuando se informa y exige rol administrativo para las rutas de gestión. Cada usuario recibe sus pedidos. Las vistas administrativas acceden al conjunto de pedidos y costos. La tienda y el chat usan nodos de texto para mostrar contenido. El administrador utiliza `esc` en las plantillas de datos y `textContent` en los avisos. Estos controles de presentación son independientes del enlace de parámetros SQL.

## Verificación reproducible

Desde la carpeta principal, ejecutar `python -B qa_sql.py`. Solo requiere la biblioteca estándar de Python. Analiza el árbol sintáctico de los archivos Python del primer nivel, sin importar la aplicación, iniciar el servidor, abrir una base ni enviar solicitudes. Devuelve un código distinto de cero si detecta una desviación.

| Evidencia en esta versión | Resultado |
|---|---:|
| Consultas de aplicación con valores separados | 49 |
| Consultas fijas sin valores externos | 14 |
| Llamadas a `rows` ya incluidas entre las anteriores | 6 |
| Inicialización del esquema | 1 |
| Consultas parametrizadas auxiliares de `test_afg.py`, contabilizadas aparte | 2 |

Se exigen literales en las llamadas directas a `execute`, `executemany` y al auxiliar `rows`. La prueba distingue marcadores posicionales `?` y con nombre, y comprueba el número de elementos de tuplas explícitas. Las consultas constantes de inicialización, transacción y lectura fija pueden carecer de parámetros.

Se admiten dos excepciones estructurales.

1. `create_app` inicializa la base mediante una sola llamada a `executescript(SCHEMA)`. La prueba exige que el esquema tenga una única asignación literal a nivel de módulo.
2. `rows(sql, args)` delega en `g.db.execute(sql, args)`. La prueba compara la estructura completa de la función con su definición aprobada y verifica los literales en cada llamada. Esta delegación no se suma como consulta independiente.

## Límites y próximos controles

La prueba cubre el patrón actual de SQLite. No analiza semánticamente toda la gramática SQL ni resuelve acceso dinámico a métodos, otros controladores, módulos anidados, claves de diccionarios en ejecución o los valores de iteradores. Si cambia la arquitectura, ampliar el alcance antes de aceptar el cambio. El resultado tampoco certifica la seguridad de la aplicación.

1. Alinear la obligatoriedad de la descripción y probar los límites con caracteres fuera del plano básico. HTML mide unidades UTF-16 y Python cuenta puntos de código.
2. Exigir la versión previa del stock en toda modificación de inventario. Comprobar que una segunda edición desactualizada devuelve conflicto y conserva la reserva.
3. Limitar la respuesta del asistente a productos publicados y datos necesarios para la consulta. Mantener las pruebas de permisos, expiración y reservas simultáneas junto a la verificación estática.
