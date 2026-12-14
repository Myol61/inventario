from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator

from inventario.lectura import leer_datos_qr
from inventario.registro import ARCHIVO, ArchivoRegistroError, guardar_registro

aplicacion = FastAPI(
    title="Inventario",
    description="Formulario para registrar inventario mediante códigos QR",
    version="1.0.0",
)
PAGINA = Path(__file__).parent / "static" / "index.html"


class Registro(BaseModel):
    codigo: str = Field(max_length=250)
    nombre: str = Field(max_length=250)
    cantidad: str = Field(max_length=100)
    lote: str = Field(max_length=250)
    maquina: str = Field(max_length=250)
    consecutivo: str = Field(max_length=100)

    @field_validator("*")
    @classmethod
    def campos_no_vacios(cls, valor: str) -> str:
        valor = valor.strip()
        if not valor:
            raise ValueError("Los campos no pueden estar vacíos.")
        return valor


@aplicacion.get("/", include_in_schema=False)
async def formulario():
    return FileResponse(PAGINA, media_type="text/html; charset=utf-8")


@aplicacion.get("/inventario")
async def leer_inventario():
    return {"mensaje": "Inventario listo para registrar"}


@aplicacion.post("/api/registros", status_code=201)
async def crear_registro(registro: Registro):
    try:
        guardar_registro(registro.model_dump())
    except ArchivoRegistroError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
    return {"mensaje": "Registro guardado correctamente."}


@aplicacion.get("/api/registros/archivo", include_in_schema=False)
async def descargar_registros():
    if not ARCHIVO.exists():
        raise HTTPException(
            status_code=404, detail="Aún no hay registros guardados."
        )
    return FileResponse(
        ARCHIVO,
        filename="registros.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@aplicacion.post("/api/qr")
async def interpretar_qr(contenido: dict[str, str]):
    texto = contenido.get("texto", "")
    try:
        return leer_datos_qr(texto)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
