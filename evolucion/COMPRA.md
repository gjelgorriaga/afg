# AFG · Favoritos, búsqueda y compra

Controles con ciclos_compra.py en Chromium. La cuenta y el inventario son ficticios. Las comparaciones de precios se hacen en el servidor además del navegador.

| Ciclo | Crítica | Decisión | Verificación | Aprendizaje |
|---|---|---|---|---|
| 76 | La lista de favoritos no decía cuántos seguían publicados. | Contar los artículos visibles. | Dos de tres identificadores tienen ficha. Se muestran dos. | Excluir referencias antiguas del total. |
| 77 | Solo se distinguían los agotados. | Mostrar unidades bajo el precio de cada favorito. | Nueve unidades de Jarrón Arena en la prueba. | Reutilizar la etiqueta de la ficha. |
| 78 | Al quitar una fila el foco volvía al encabezado. | Llevar el foco al control de recuperación y anunciar la baja. | El botón Deshacer recibe el foco. | Probar qué pasa al desaparecer el elemento activo. |
| 79 | Quitar por error obligaba a buscar de nuevo. | Restaurar el favorito y volver a su nombre. | Enter restituye dos filas y selecciona la recuperada. | Probar la reversión con teclado. |
| 80 | Otra pestaña podía dejar corazones desactualizados. | Escuchar cambios de almacenamiento y actualizar grilla y lista. | Segunda pestaña modifica favoritos y queda un artículo. | Probar cambios fuera de la ventana activa. |
| 81 | Buscar solo espacios cerraba el panel. | Desactivar la acción mientras no hay texto útil. | Tres espacios no habilitan Buscar. | Normalizar antes de habilitar. |
| 82 | La búsqueda vacía no ofrecía ideas. | Sugerir ambientes y previsualizar productos con fotos. | Living muestra varias fichas, una foto decodificada y sin desborde a 320 px. | La selección usa palabras del catálogo de muestra. Conviene etiquetar ambientes al ampliarlo. |
| 83 | Sin coincidencias había que borrar a mano. | Agregar Limpiar y explorar. | Vuelven tres ambientes y el foco al campo. | Conservar un camino de salida aun con cero resultados. |
| 84 | No se podía comprobar la clave escrita. | Agregar un control de visibilidad. | El tipo cambia y se anuncia su estado. | Restablecer la máscara ante errores. |
| 85 | Cambiar de ingreso a registro borraba el correo. | Conservar solo la dirección al alternar. | Mismo correo y contraseña vacía. | No trasladar secretos entre formularios. |
| 86 | El fallo de acceso dejaba la contraseña en el campo. | Vaciar y enfocar la clave y mantener el correo. | Tras el aviso queda vacío y enfocado. | No interrumpir otro panel si la respuesta llega tarde. |
| 87 | Ingresar desde el carrito no daba opción de regresar. | Agregar retorno contextual. | Volver al carrito abre el panel correcto. | Conservar el punto de entrada. |
| 88 | Un correo largo empeoraba la lectura de Mi cuenta. | Separar identidad y acciones en un bloque ajustable. | Correo de más de 190 caracteres sin desborde. | Probar identificadores largos en móvil. |
| 89 | Sin compras solo se ofrecía volver a la cuenta. | Enlazar la colección desde el historial vacío. | Cierra el diálogo y muestra 20 productos. | Dar una acción útil al historial vacío. |
| 90 | En varias unidades se confundían precio y subtotal. | Indicar precio por unidad y subtotal de fila en negrita. | Tres unidades suman $ 4.470 y con la lámpara $ 7.360. | Verificar ambas cifras por separado. |
| 91 | Controles de cantidad idénticos entre filas. | Agruparlos bajo el nombre de producto. | Grupo identificado como Cantidad de Jarrón Arena. | No depender de la proximidad visual. |
| 92 | Quitar una línea completa perdía su cantidad. | Permitir deshacer mediante la operación de carrito validada por el servidor. | Al quitar y recuperar vuelven dos filas y tres unidades en la primera. | La restauración también debe respetar stock. |
| 93 | El botón de sumar se desactivaba sin motivo visible. | Explicar si se alcanzó el stock o el límite por pedido. | Tres de tres unidades muestran el aviso y desactivan sumar. | Explicar los límites junto al control. |
| 94 | El total incluía filas que no podían reservarse. | Excluir filas inválidas y mostrar subtotal disponible. | Queda solo la lámpara de $ 2.890 y la reserva se bloquea. | No presentar una cifra parcial como definitiva. |
| 95 | El usuario debía sumar cantidades para validar su compra. | Contar unidades y destacar el total en un bloque. | Tres más una se muestran como cuatro. | Distinguir unidades de referencias. |
| 96 | Un cambio de precio podía pasar inadvertido al reservar. | Refrescar y contrastar las líneas al confirmar, también dentro de la transacción. | El cambio de $ 1.490 a $ 1.600 exige revisar. Una vista antigua revierte el descuento de stock y la válida crea un pedido por $ 7.690. | Comparar el detalle dentro de la transacción y calcular con datos del servidor. |
| 97 | La reserva a punto de vencer se veía como una nueva. | Destacar los últimos dos minutos con borde y contraste. | A 70 segundos el reloj resalta y marca 01. | Mantener el tiempo textual. |
| 98 | Un reloj local adelantado dejaba la reserva sin recuperación. | Consultar de nuevo el estado desde el aviso. | Una reserva vigente en el servidor vuelve a habilitar el pago simulado. | El servidor decide la vigencia. |
| 99 | El importe del pedido se perdía en el nombre de cada pieza. | Separar el valor y alinear los importes a la derecha. | Dos líneas, la primera suma $ 4.800. | Mantener la cifra histórica aunque cambie el catálogo. |
| 100 | El pago de prueba quedaba lejos del aviso general de simulación. | Identificarlo junto a la acción. | Aviso visible a 320 px y retirado después de simular el pago. | Repetir información crítica en el paso donde se decide. |
