# RestoBot IA v1.7 — actualización de búsqueda y detalle de productos

Esta entrega conserva la versión 1.7 e incorpora las mejoras de navegación del catálogo:

- Favicon SVG con la identidad visual de RestoBot IA.
- Búsqueda y filtros de restaurantes y productos.
- Vista ampliada de producto desde la carta pública. El cliente puede abrir «Ver detalles» para consultar la imagen, el nombre, la categoría, la descripción completa, la disponibilidad y el precio. Desde el mismo cuadro puede agregar el producto al carrito.
- El cuadro de detalle se cierra mediante el botón superior, clic fuera del cuadro o tecla Escape, y adapta su distribución a móviles.

La vista utiliza los datos existentes del catálogo; no agrega información de ingredientes, alérgenos o personalizaciones que no esté registrada. No requiere cambios de backend ni migraciones de Supabase.

## Verificación

La modificación está limitada al componente de carta pública y sus estilos. No se ejecutó una compilación de Vite en este entorno porque la instalación de dependencias no terminó correctamente; por tanto, la compilación completa queda pendiente de validación en el entorno del proyecto.
