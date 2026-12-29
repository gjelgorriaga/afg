# AFG · Cinco revisiones integrales

Coordinación implementó e integró. Frontend verificó en 320 × 680, backend revisó el flujo de datos y QA realizó comprobaciones complementarias en 1360 × 800. La revisión de escritorio fue previa al ajuste final del listado. Después se verificó la versión integrada con qa_cinco.py y recorridos.py. No se publicó la tienda.

| Área | Hallazgo y cambio | Evidencia y regla de regresión |
|---|---|---|
| Ambientes | La selección retenía el ambiente anterior, el stock podía estar viejo y solo se mostraban cuatro resultados. Al abrir Buscar se actualiza la tienda y se listan todas las coincidencias disponibles del ambiente. | QA recuperó Comedor al volver de la ficha. El control final compara todos los identificadores, excluye una lámpara agotada y limpia el ambiente al regresar. |
| Favoritos | La disponibilidad podía quedar vieja. Se lee el estado al abrir, conservando la selección del navegador. | Se verificó el cambio a cero sin perder el favorito y el regreso a una unidad. |
| Acceso | La contraseña revelada permanecía visible al cambiar de ventana. Se vuelve a ocultar al perder foco de ventana u ocultarse la pestaña. | Probar ingreso y registro, tipo de campo y estado accesible del botón. |
| Catálogo y chat | Los resultados archivados conservaban precio y acción. Se retira el precio y se deshabilita la tarjeta. | Producto archivado sin enlace activo. QA comprobó también un cambio a $999 sin stock y la compra bloqueada. |
| Privacidad | La sesión cerrada dejaba la conversación y el borrador en memoria visible. Se limpian y se descartan respuestas previas. | Reabrir sin mensajes ni borrador y comprobar sesión anónima en el servidor. |

Pruebas permanentes con Python, Playwright y Chromium, mediante python qa_cinco.py. También pasaron qa_cliente.py, qa_gestion.py, qa_asistencia.py, qa_sql.py y test_afg.py. Los pagos permanecen simulados. Esta revisión interna no certifica conformidad ni sustituye una auditoría externa de producción.
