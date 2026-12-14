CAMPOS = ("codigo", "nombre", "cantidad", "lote", "maquina", "consecutivo")


def leer_datos_qr(texto: str) -> dict[str, str]:
    valores = [valor.strip() for valor in texto.split(",")]
    if len(valores) != len(CAMPOS):
        raise ValueError(
            "El QR debe contener exactamente seis campos separados por comas."
        )
    if any(not valor for valor in valores):
        raise ValueError("El QR no puede contener campos vacíos.")
    return dict(zip(CAMPOS, valores, strict=True))
