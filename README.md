# Inventario

Formulario web para escanear códigos QR y guardar registros de inventario en un archivo Excel.

El QR debe contener seis valores separados por comas y en este orden: `Codigo, Nombre, cantidad, lote, maquina, consecutivo`. Después de escanear, revisa los campos y confirma el guardado. La cantidad y el consecutivo se conservan como texto para mantener ceros iniciales.

## Ejecutar

```bash
uv sync
uv run inventario
```

Abre <http://127.0.0.1:8000>. Permite el acceso a la cámara cuando el navegador lo solicite; fuera de `localhost`, la cámara requiere HTTPS. Los registros confirmados se agregan a `registros.xlsx` en la raíz del proyecto. Usa **Descargar Excel** en el formulario para descargar el archivo.
