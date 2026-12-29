# AFG Decoraciones · Seguridad de la versión local

**Uso local de prueba**  
Usá datos ficticios y mantené el servicio en la interfaz local. La confirmación de pago es una simulación. Un pedido marcado como pagado en este entorno carece de valor comercial. No despaches mercadería a partir de ese estado.

## Alcance de la evaluación

Se evalúan controles de la aplicación sobre un equipo de desarrollo. Quedan fuera de esta evaluación el alojamiento público, equipos de los operadores, proveedores, procesos internos, pasarela de pago e infraestructura de red. Una persona con acceso al sistema de archivos del equipo puede acceder a la base local según sus permisos. Protegé el equipo con bloqueo automático, usuario propio, actualizaciones y cifrado de disco.

ISO/IEC 27001 define requisitos para gestionar la seguridad de la información dentro de una organización. ISO/IEC 27002 aporta pautas sobre los controles. La siguiente matriz es una selección técnica orientativa. **No se realizó una auditoría de conformidad, ni se obtuvo una certificación.** Una prueba que pasa cubre el caso ejecutado y no garantiza la ausencia de fallas.

## Matriz de controles y evidencias

La numeración corresponde a ISO/IEC 27002:2022. Para el anexo A de ISO/IEC 27001:2022 se agrega el prefijo A. Cada fila identifica una contribución parcial o una brecha.

| Control | Evidencia en la versión local | Qué queda por demostrar antes de operar |
|---|---|---|
| 5.15, 5.18, 8.2 y 8.3 · Acceso y privilegios | La API distingue visitante, cliente y administrador. Las pruebas verifican la edición reservada al administrador y la separación de pedidos entre dos clientes. | Asignar cuentas nominales, documentar altas y bajas, revisar permisos y conservar constancia. |
| 5.17 y 8.5 · Autenticación | El ingreso administrativo exige contraseña y un código temporal generado por la app de autenticación. Se prueba el cambio de sesión y la salida. | Custodiar la semilla del segundo factor separada de la contraseña, definir recuperación de acceso y ensayar revocación. |
| 8.26 y 8.28 · Requisitos y programación segura | La prueba de modificación del carrito verifica que el servidor exija un token contra solicitudes falsificadas. Se evalúan también la política de contenidos del navegador y las propiedades de la cookie. | Validar todas las rutas y las cabeceras finales con el servidor web de producción. |
| 8.29 y 8.33 · Pruebas y datos de prueba | Base temporal independiente, clientes simulados y pruebas sobre el ciclo de vida de las reservas. Dos compradores compiten por la última unidad en un caso concurrente. | Automatizar la ejecución por versión, conservar resultados y completar una revisión independiente contra OWASP ASVS. |
| 8.13 y 5.30 · Respaldo y continuidad | Sin evidencia de restauración en infraestructura separada. | Definir cuánto tiempo y cuántos datos se pueden perder. Cifrar respaldos, separar credenciales y comprobar periódicamente la recuperación de pedidos, productos e imágenes. |
| 8.15 y 8.16 · Registros y supervisión | El panel muestra hasta 100 eventos recientes de la tabla local de auditoría. El esquema registra una descripción y la fecha. | Registrar fecha, actor, acción, objeto y resultado. Excluir contraseñas, códigos, cookies y tokens. Alertar sobre cambios de permisos o actividad administrativa inusual. |
| 8.8 y 8.32 · Actualizaciones y cambios | Las pruebas funcionales permiten detectar algunas regresiones. | Inventariar dependencias directas y transitivas, revisar avisos de seguridad y documentar la prueba y reversión de cada cambio. |
| 8.24 y 8.31 · Cifrado y separación de entornos | El acceso local usa HTTP sobre 127.0.0.1. La cookie usa Secure únicamente cuando el servidor detecta HTTPS. | Separar datos y secretos por entorno, verificar HTTPS, cookies Secure, cifrado de discos, rotación de secretos y restauración. |
| 5.24 a 5.27, 5.34 · Incidentes y privacidad | Sin evidencia de procedimientos operativos o de una evaluación jurídica de privacidad. | Designar al responsable, definir retención y eliminación, revisar obligaciones ante la autoridad uruguaya, practicar un incidente y registrar la corrección. |

## Operación en el equipo de prueba

- **Credenciales.** El alta interactiva local guarda el correo del administrador, una derivación de la contraseña con scrypt y la semilla del segundo factor en `instance/admin.json`. La semilla es legible para quien tenga acceso al archivo. Escaneá el código en un dispositivo separado y cerrá la consola al terminar la sesión de trabajo. No saques capturas del código. Si se expuso la semilla, dejá de usarla y reemplazala antes de continuar.
- **Almacenamiento.** `instance/store.sqlite3` contiene las cuentas, sesiones, productos, imágenes cargadas, pedidos y movimientos. No compartas el directorio `instance` ni lo incluyas en repositorios o archivos de distribución. Si hacés una copia local de prueba, detené la aplicación antes de copiar y protegé el respaldo con cifrado y acceso restringido.
- **Sesiones.** El servidor configura la cookie con HttpOnly y SameSite estricto. La sesión administrativa vence al superar 15 minutos de inactividad, la de cliente al superar una hora y ambas tienen un máximo de 12 horas. El servidor verifica los plazos al procesar solicitudes. Cerrá la sesión y bloqueá el equipo al retirarte. Una página ya dibujada puede seguir mostrando información aunque el servidor haya vencido la sesión.
- **Carga de fotos.** El servidor acepta formatos JPEG, PNG y WebP estáticos, hasta 16 megapíxeles. La solicitud completa debe caber en 5 MiB. Redimensiona y vuelve a codificar como JPEG. El reprocesado no oculta texto o información sensible visible dentro de la foto. Publicá únicamente material autorizado y revisado.
- **Concurrencia.** Las operaciones de la API comparten un bloqueo de escritura de SQLite. Es adecuado para ensayos de bajo volumen. Antes de atender público, medí la latencia con clientes simultáneos y revisá la capacidad de la base, los límites de autenticación y la ejecución de tareas pesadas.

## Cómo volver a comprobar la versión

Desde la carpeta del proyecto, con las dependencias instaladas, ejecutá el comando siguiente.

```sh
python -m unittest -v test_afg
```

El cliente de Flask invoca la aplicación dentro del proceso. La prueba de vencimiento adelanta el vencimiento de un pedido ficticio en su base temporal. El caso concurrente es una verificación funcional puntual. Para evaluar capacidad, tiempos de respuesta y bloqueos hace falta una prueba de carga en un ambiente separado. Si falla un caso, conservá el resultado, corregí el problema y repetí la suite completa antes de distribuir una nueva versión.

### Verificaciones puntuales adicionales

Se comprobaron por separado, con cuentas ficticias, tres cambios de la versión local. Estos casos no se suman al conteo del script de ciclos.

| Pasos para reproducir | Resultado observado |
|---|---|
| Subir una imagen como administrador, consultar su enlace como visitante, archivar el producto y volver a consultarlo desde ambas cuentas. | La imagen cargada responde 200 antes del archivo. Una vez archivada, responde 404 al visitante y 200 al administrador. Esto no retira copias ya descargadas ni las fotos estáticas de ejemplo. |
| Agregar un artículo al carrito con la cuenta administrativa e intentar reservar. | El servidor responde 403 y exige una cuenta de cliente. |
| Abrir la edición, reservar una unidad desde otra cuenta y guardar con el stock anterior en el campo `expected_stock`. Volver a cargar el producto y guardar con el dato actualizado. | El servidor responde 409 al primer intento y conserva la reserva. La edición actualizada se guarda correctamente. Este control protege el stock cuando el formulario envía ese campo. |

## Condiciones para pasar a producción

1. **Despliegue.** Mantené la instalación de prueba de Waitress en local. Configurá un entorno de producción, proxy con HTTPS, dominios permitidos, límites de solicitudes y recursos, bloqueo de acceso web a la base y a archivos de configuración. Activá la política de transporte estricto una vez comprobado HTTPS. Verificá que el servidor conserve la IP correcta del cliente detrás del proxy.
2. **Identidad y datos.** Separá los secretos del código y de los respaldos de datos. Revocá credenciales de prueba, prepará recuperación de cuentas, usá permisos mínimos y verificá que cada operador tenga cuenta propia. Revisá la política de privacidad y el tratamiento de datos de los compradores en Uruguay.
3. **Pagos.** Retirá el mecanismo de pago simulado del servidor que atienda al público. Usá una página de pago alojada por el proveedor. No pidas ni almacenes números de tarjeta o códigos de seguridad. Verificá las notificaciones según la documentación del proveedor y consultá el pago desde el servidor. Comprobá beneficiario, importe, moneda, estado e identificador único del pedido antes de confirmarlo. Procesá cada pago una sola vez y conciliá los pagos tardíos con las reservas vencidas. Acordá el alcance de PCI DSS con el adquirente. Externalizar el pago deja obligaciones para el comercio.
4. **Operación.** Documentá y probá la restauración, los permisos, las alertas, las actualizaciones y el procedimiento de respuesta a incidentes. Registrá el responsable, la fecha, las evidencias y la aceptación del riesgo residual para cada punto pendiente.
5. **Gestión ISO.** Definí el alcance del sistema de gestión, inventariá los activos y responsables, evaluá riesgos, elaborá el plan de tratamiento y la declaración de aplicabilidad. Contrastá cada control con la edición vigente y sus enmiendas. Realizá auditoría interna, revisión de dirección y seguimiento de acciones correctivas antes de considerar una certificación externa.

## Referencias oficiales

- [ISO/IEC 27001:2022 · Requisitos del sistema de gestión](https://www.iso.org/standard/27001)
- [ISO/IEC 27002:2022 · Controles de seguridad de la información](https://www.iso.org/standard/27002)
- [OWASP ASVS 5.0.0 · Verificación de seguridad de aplicaciones](https://asvs.owasp.org/)
- [Flask · Seguridad web](https://flask.palletsprojects.com/en/stable/web-security/) y [despliegue](https://flask.palletsprojects.com/en/stable/deploying/)
- [PCI Security Standards Council · Responsabilidades del comercio cuando delega los pagos](https://www.pcisecuritystandards.org/faqs/1604/)
- [Unidad Reguladora y de Control de Datos Personales de Uruguay](https://www.gub.uy/unidad-reguladora-control-datos-personales/)

## Separación entre prueba y entrega

Cada pedido de esta versión informa payment_mode igual a simulation y fulfillment_authorized igual a false. Los estados históricos paid, shipped y delivered solo representan pasos del simulador. No vincularlos con envíos físicos. Los botones de administración simulan envío y entrega. La aplicación no integra una pasarela ni una logística de producción.

Antes de habilitar ventas, retirar la ruta de pago simulado. La autorización de despacho debe depender de una confirmación del proveedor verificada en el servidor, con identificador de operación único, pedido, importe, moneda y estado conciliados. Incluir manejo de reintentos y eventos duplicados. No usar como comprobante la redirección del navegador.

Referencias de diseño de OWASP

- [Prevención de inyección SQL](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
- [Integración de pasarelas](https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Payment_Gateway_Integration_Cheat_Sheet.html)

## Asesorías y entregas

Usar fotos y direcciones ficticias. El cliente titular y Administración pueden consultar las imágenes. La aplicación guarda las fotos recodificadas y la información del pedido en la base local. Antes de usar datos reales, definir permisos del personal, plazos de conservación y borrado, incluidos los respaldos. No compartir la carpeta instance.

La reserva de carrito vence a los 15 minutos y se gestiona en transacciones SQLite. Antes de exponer la tienda a Internet, incorporar límites de reservas por identidad y origen y mecanismos contra automatización abusiva. Las sesiones anónimas pueden apartar productos durante ese plazo.
