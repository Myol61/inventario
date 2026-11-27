import fastapi


aplicacion= fastapi.FastAPI(title="Inventario", description="API para el inventario de productos", version="1.0.0")

@aplicacion.get("/inventario")
async def leer_inventario():
    return {"mensaje": "Inventario leído correctamente"}