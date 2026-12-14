def main() -> None:
    import uvicorn

    uvicorn.run("inventario.main:aplicacion", host="127.0.0.1", port=8000)
