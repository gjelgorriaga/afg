## Actualización de fichas y compra

Se conservan los archivos de pruebas anteriores como historial. No hay una meta de ciclos en curso ni se ejecutan pruebas al iniciar la tienda. Los pagos son simulados. No despachar productos. Antes de actualizar, detené la aplicación y respaldá instance. El ZIP no contiene datos privados. Si ya usabas la versión local, conservá tu carpeta instance. El servidor agrega la tabla de especificaciones al iniciar.

En Administración → Productos, editá una ficha y desplegá «Medidas, materiales y cuidados». Indicá las unidades y usá datos de proveedor. Los campos vacíos se omiten. Los artículos de ejemplo no tienen medidas verificadas. Los valores usados en pruebas son ficticios y se descartan.

Ver evolucion/REFERENCIAS.md para los criterios de producto. La comprobación puntual de edición y navegación está en qa_integracion.py. Las notas separadas por área documentan trabajo parcial anterior. No constituyen una certificación.

# AFG Decoraciones · Versión local de prueba

## Primer inicio

1. Descomprimí el ZIP en una carpeta privada de tu computadora, fuera de carpetas compartidas. Usá Python 3.12 de 64 bits con el lanzador de Python para Windows. Para la primera instalación necesitás Internet.
2. En Windows x64 hacé doble clic en Iniciar.cmd. En Linux o macOS con Python 3.12 y venv, abrí una terminal en la carpeta y ejecutá `sh iniciar.sh`. El inicio crea un entorno virtual e instala dependencias. Windows usa un listado con versiones y huellas de integridad para esa plataforma. Para otros sistemas se fijan las versiones directas.
3. La primera vez, escribí tu correo de administración, una contraseña exclusiva de 12 a 128 caracteres y repetila. La contraseña se escribe sin mostrarla en pantalla. Escaneá el código con un autenticador en otro dispositivo o ingresá la clave manual. Confirmá con el código de seis dígitos. Protegé la clave de recuperación en un gestor de contraseñas. No compartas la consola ni la carpeta instance. La semilla queda en esa carpeta en texto legible. Usá cifrado de disco.
4. Mantené la terminal abierta. La tienda se abre en [127.0.0.1:8080](http://127.0.0.1:8080/). El [administrador](http://127.0.0.1:8080/admin) pide el correo, la contraseña y un código vigente. Esperá al próximo código si ya usaste el anterior para iniciar sesión. Para apagar la tienda, presioná Ctrl+C y cerrá la ventana de la terminal.

## Recorrido recomendado

- Abrí la tienda en una ventana privada para usar una sesión de cliente distinta de la administrativa. Sumá un producto al carrito y creá una cuenta ficticia. Confirmá la reserva, que dura 15 minutos, y simulá el pago. No hay cargos, correos reales ni despachos automáticos.
- En Administración, actualizá Pedidos y marcá el envío y la entrega. En Resumen podés filtrar por antigüedad del pedido y exportar ventas simuladas a CSV. El margen bruto descuenta solo el costo del producto registrado en el pedido. Los importes son pesos uruguayos enteros.
- En Productos, soltá una foto en el recuadro de alta o pulsá Nuevo producto. Completá los datos. La ficha se guarda antes de la foto. Si la foto falla, editá la ficha existente. Usá JPEG, PNG o WebP estáticos de menos de 5 MiB y hasta 16 megapíxeles.
- Arrastrá un artículo sobre otro para reordenar. Soltalo en la zona de archivo para ocultarlo y conservar su historial. En pantalla táctil también podés usar las flechas y los botones Archivar y Publicar. Si cambia el stock mientras editás, cerrá el formulario, actualizá y volvé a abrirlo.
- El catálogo contiene veinte ejemplos con fotos generadas y valores ficticios. Reemplazalos por imágenes y datos propios antes de vender.

## Evidencia de pruebas

Se ejecutaron 80 ciclos de regresión durante el desarrollo. Cada ciclo repite las 13 pruebas de test_afg.py y agrega un recorrido para uno de los 20 productos y uno de cuatro desenlaces. El archivo revisiones.csv documenta las 1.120 ejecuciones. Son pruebas automatizadas con casos compartidos. No representan 80 auditorías independientes. Ver SEGURIDAD.md para los cambios verificados por separado. Se volvió a ejecutar la suite base al cierre.

El recorrido en Chromium cubre compra móvil simulada, despacho y entrega, acceso con doble factor, edición de inventario, ordenamiento y archivo por arrastre, carga de foto y salida. pantallas.csv registra el desborde horizontal del documento en la portada y en Productos a 80 anchos, de 320 a 1.900 píxeles. Esto no mide accesibilidad integral, velocidad ni compatibilidad con todos los dispositivos. La aplicación se verificó en Linux. El lanzador de Windows no se ejecutó en Windows.

Para repetir la suite en el entorno virtual, usá `python -m unittest -v test_afg`. Para los 80 ciclos, `python revisar.py` usa siete procesos y puede consumir bastante memoria. Para la prueba de navegador, instalá Playwright en un entorno de pruebas con las dependencias del proyecto, ejecutá `python -m playwright install chromium` y luego `python navegador.py`. Los scripts vuelven a generar los CSV y usan bases temporales.

## Límites de esta entrega

No expongas el puerto a Internet. El pago simulado marca los pedidos como pagos para probar el flujo. Antes de operar faltan pagos reales con confirmación del proveedor, envíos y direcciones, correos, recuperación de cuentas, respaldos automáticos con restauración comprobada, infraestructura HTTPS y evaluación de seguridad y privacidad. También quedan pendientes promociones, editor de banners, WhatsApp, analítica de visitas, conversión y abandono. La documentación de seguridad detalla las brechas de gestión y de operación.

## Cambios desde la primera versión

El arranque local cierra las sesiones de todos los usuarios para impedir que una restauración reactive accesos anteriores. Los carritos de invitados se descartan al reiniciar. Los pedidos y carritos asociados a cuentas se conservan. Para restaurar una copia de prueba, detené la aplicación antes de reemplazar los datos. Protegé la base y usá el mismo administrador.

Se retoma el esquema de cuatro agentes (coordinación, diseño y frontend, backend, auditoría y pruebas). Los hallazgos iniciales están en evolucion/REVISION_TECNICA.md. Los ciclos de diseño se cuentan en evolucion/REGISTRO.md. Las 1.120 ejecuciones del primer informe permanecen como historial de la versión original. La suite actual agrega una prueba de restauración. Para verificar la interfaz podés usar visual.py, estados.py, interaccion.py y navegador.py con Playwright y Chromium en el entorno de pruebas.

## Navegación, imágenes y reanudación

Cada producto recibe un enlace local como http://127.0.0.1:8080/?producto=1 que requiere la tienda en ese equipo. El editor permite revisar una foto antes de guardarla. Los productos sin imagen muestran un marcador. Un carrito desactualizado ofrece corregir la cantidad al volver a abrirlo.

Para comprobar estos recorridos, ejecutá también fichas.py y catalogo.py con Playwright y Chromium. El registro de diseño identifica la última ronda verificada. El script empaquetar.py crea un ZIP a partir de una lista de archivos del proyecto de desarrollo, excluyendo datos de la instalación.

## Búsqueda y pedidos

El buscador muestra coincidencias mientras escribís. Si no hay resultados, elegí Editar búsqueda. En el celular, una cuenta con pedidos tiene un acceso directo debajo de la cabecera. El botón de reserva activa se actualiza con la información de la tienda y consulta nuevamente al servidor al abrirlo.

En Administración, Productos permite filtrar por nombre y publicación. Limpiá los filtros para volver a ordenar el catálogo. En Resumen, Por reponer lleva al detalle de los artículos con tres o menos unidades disponibles. En Pedidos, Por enviar muestra los pagos simulados que siguen sin despachar. La compra de prueba nunca autoriza un envío real. Probá estos recorridos con recorridos.py y operaciones.py en el mismo entorno de Chromium.

## Disponibilidad y asistente

El catálogo y la ficha muestran la disponibilidad sobre las fotos. La cifra corresponde a la última consulta. El stock se aparta al agregar cada artículo al carrito. El asistente flotante usa reglas locales para consultar precios, categorías, stock y preguntas frecuentes. En la ficha se puede tocar «Precio y stock» para actualizar la disponibilidad. El texto de la conversación permanece en memoria en la página y no se envía a un proveedor externo. No hay modelo generativo ni atención humana conectada. Las compras siguen siendo simuladas.

Para verificar estas funciones con el entorno de pruebas ejecutá python asistente.py.

## Información y control de calidad

«Sobre nosotros» y «Preguntas frecuentes» se abren desde el pie o el asistente. El relato es ficticio. Para personalizarlo editá las plantillas about y faq de static/index.html. Reemplazá el relato y las condiciones de la demostración antes de cualquier publicación.

Al retomar el trabajo, leer evolucion/REGISTRO.md, evolucion/CAMPOS.md y evolucion/CONTROL.md. Usar los cuatro responsables originales. La coordinación valida los cambios, frontend revisa presentación y accesibilidad, backend mantiene los controles de datos y QA verifica de forma independiente cada corrección. Al detectar un error registrar el síntoma, la causa y una prueba reproducible. Mantener esa prueba en los próximos lotes. La continuidad depende de conservar estos archivos.

- python qa_sql.py verifica la política de consultas.
- python qa_comercio.py ejecuta los 80 casos defensivos en bases temporales. Son distintos de los 80 recorridos históricos de revisar.py.
- python -m unittest test_afg ejecuta los controles funcionales originales y la restauración.
- python qa_info.py comprueba la navegación, el teclado y la disponibilidad en Chromium con Playwright.

## Cinco revisiones con agentes

Ver evolucion/REVISIONES5.md y ejecutar python qa_cinco.py con el entorno de navegador de pruebas.

## Asesoramiento y entrega

Desde Asesoramiento de interiores, ingresá con una cuenta de cliente, describí el ambiente e indicá un presupuesto en pesos uruguayos. Podés adjuntar hasta cuatro fotos JPG, PNG o WebP de hasta 5 MiB y 16 megapíxeles cada una. El equipo responde desde Administración → Asesorías. La respuesta aparece en Mi cuenta → Mis asesorías.

Tras el pago simulado, Mis pedidos permite ver y descargar una factura PDF sin validez fiscal. El PDF usa WinAnsi y sustituye caracteres incompatibles por «?». Mientras el pedido esté pagado, podés elegir o modificar el retiro en el local o el envío por DAC. Se registra la preferencia sin cotizar flete ni generar despachos.

Para probar estos cambios usá `python -m unittest qa_nuevo` y, con Playwright y Chromium instalados, `python qa_estudio.py`.

## Políticas y reserva de carrito
El stock disponible se descuenta de forma transaccional al sumar unidades al carrito. Cada línea tiene 15 minutos de reserva sin extensión al editar cantidad; quitarla, cerrar sesión o vencer el plazo libera las unidades. Confirmar el pedido convierte el apartado en una reserva de pago durante otros 15 minutos, sin descontar dos veces. Al migrar una base anterior se descartan carritos antiguos, porque nunca habían descontado stock. Los pedidos se conservan.

Las políticas del pie de página son propuestas pendientes de validación comercial. Los enlaces sociales están en static/index.html. El WhatsApp es provisional. Los medios de pago reales, el flete y los despachos aún no están integrados.
