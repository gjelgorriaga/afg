# Primera revisión multidisciplinaria · AFG

**Decisión de dirección** — Apta para demostración local. Mantener bloqueadas las ventas reales. Esta revisión se registra aparte del contador de diseño.

| Área | Evidencia y decisión | Comprobación o criterio para cerrar |
|---|---|---|
| Seguridad | Pendiente. La configuración local conserva la clave de segundo factor en el mismo archivo que la derivación de la contraseña. | Separar custodia en producción y comprobar alta y recuperación sin secretos persistentes en registros ni archivos distribuidos. |
| ISO | Pendiente. La tabla de auditoría solo registra acción y fecha. | Vincular operador, objeto, resultado y alerta. Asignar responsable y evaluar los controles de SEGURIDAD.md. |
| Pagos | Bloqueante. El cliente puede confirmar una operación simulada. | Eliminar esa ruta en producción, verificar proveedor, beneficiario, importe y moneda, conciliar duplicados y cobros tardíos. |
| Infraestructura | Corregido en local. Una copia conservaba sesiones de cliente. El reinicio ahora invalida todas las sesiones, incluidos los carritos anónimos. | test_restauracion_invalida_sesion comprueba que la cookie previa no da acceso y el pedido se recupera al volver a autenticar. Falta recuperación ante desastre en infraestructura real. |
| Normativa uruguaya | Pendiente. El registro de prueba carece de información de privacidad del comercio real. | Antes de captar datos, validar con asesor local responsable, fines, destinatarios y derechos y facilitar el aviso antes del envío. |
| Contabilidad | Pendiente. La fecha del pedido no permite atribuir un cobro a otro período. | Registrar fecha de cobro y reembolsos, conservar costos históricos y conciliar con el régimen fiscal del comercio. |
| Arte | Pendiente. En 320 × 720 se ve una franja mínima del catálogo al abrir la página. | Comparar una portada más compacta con la actual, conservar el título y el botón completos y evaluar visibilidad inicial de las dos fotos. |
| Conversión | Corregido. El total no aclaraba si incluía envíos. | interaccion.py comprueba el total de productos y la aclaración de que no se simulan envíos. |
| Cliente misterioso | Corregido en el caso probado. El cliente podía intentar una segunda reserva antes de cerrar la primera. | Se ofrece Ver mi reserva. interaccion.py comprueba la cancelación y la conservación del carrito. El servidor conserva la restricción ante operaciones simultáneas. |
| Accesibilidad | Corregido el foco al cambiar de sección administrativa. | interaccion.py recorre las cinco secciones con Enter y comprueba el foco visible. Falta evaluación con tecnologías de asistencia. |
| Rendimiento | Pendiente. La respuesta del servidor creció de 3.590 a 35.164 bytes entre 20 y 200 productos en una prueba local, sin imágenes ni red. | Probar paginación conservando búsqueda, filtros y orden sobre el catálogo completo. |
| SEO y marketing | Pendiente. El detalle conserva el título y la dirección de portada. | Abrir un enlace de producto en otra pestaña y verificar la misma ficha y título. Conservar noindex en pruebas. |

Referencias para validación

- [Ley 18.331, artículo 13](https://www.impo.com.uy/bases/leyes/18331-2008/13)
- [Mercado Pago Uruguay, notificaciones](https://www.mercadopago.com.uy/developers/es/docs/checkout-pro-orders/notifications)
- [DGI, emisores electrónicos](https://www.gub.uy/direccion-general-impositiva/comunicacion/publicaciones/estan-obligados-emisores-electronicos)
