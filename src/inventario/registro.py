import os
import tempfile
import threading
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

CAMPOS = (
    ("Codigo", "codigo"),
    ("Nombre", "nombre"),
    ("cantidad", "cantidad"),
    ("lote", "lote"),
    ("maquina", "maquina"),
    ("consecutivo", "consecutivo"),
)
NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CONTENT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
XML_NS = "http://www.w3.org/XML/1998/namespace"
ARCHIVO = Path(
    os.environ.get(
        "INVENTARIO_ARCHIVO",
        Path(__file__).resolve().parents[2] / "registros.xlsx",
    )
)
_lock = threading.Lock()


class ArchivoRegistroError(Exception):
    pass


def _columnas(cantidad: int) -> str:
    letras = ""
    while cantidad:
        cantidad, resto = divmod(cantidad - 1, 26)
        letras = chr(65 + resto) + letras
    return letras


def _leer_filas(archivo: Path) -> list[list[str]]:
    try:
        with zipfile.ZipFile(archivo) as libro:
            raiz = ET.fromstring(libro.read("xl/worksheets/sheet1.xml"))
    except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as error:
        raise ArchivoRegistroError(
            "No se pudo leer el archivo Excel existente."
        ) from error

    filas = []
    for fila in raiz.findall(f".//{{{NS}}}sheetData/{{{NS}}}row"):
        valores = []
        for celda in fila.findall(f"{{{NS}}}c"):
            tipo = celda.get("t")
            if tipo != "inlineStr":
                raise ArchivoRegistroError(
                    "El archivo Excel existente tiene un formato de celda no compatible."
                )
            texto = celda.find(f"{{{NS}}}is/{{{NS}}}t")
            valores.append(texto.text if texto is not None and texto.text else "")
        filas.append(valores)
    if not filas or filas[0] != [nombre for nombre, _ in CAMPOS]:
        raise ArchivoRegistroError(
            "El archivo Excel existente no tiene las columnas esperadas."
        )
    return filas


def _generar_xlsx(filas: list[list[str]], destino: Path) -> None:
    ET.register_namespace("", NS)
    ET.register_namespace("r", REL_NS)

    tipos = ET.Element(f"{{{CONTENT_NS}}}Types")
    ET.SubElement(
        tipos,
        f"{{{CONTENT_NS}}}Default",
        {"Extension": "rels", "ContentType": "application/vnd.openxmlformats-package.relationships+xml"},
    )
    ET.SubElement(
        tipos,
        f"{{{CONTENT_NS}}}Default",
        {"Extension": "xml", "ContentType": "application/xml"},
    )
    ET.SubElement(
        tipos,
        f"{{{CONTENT_NS}}}Override",
        {
            "PartName": "/xl/workbook.xml",
            "ContentType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml",
        },
    )
    ET.SubElement(
        tipos,
        f"{{{CONTENT_NS}}}Override",
        {
            "PartName": "/xl/worksheets/sheet1.xml",
            "ContentType": "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml",
        },
    )

    relaciones_paquete = ET.Element(f"{{{PKG_REL_NS}}}Relationships")
    ET.SubElement(
        relaciones_paquete,
        f"{{{PKG_REL_NS}}}Relationship",
        {
            "Id": "rId1",
            "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument",
            "Target": "xl/workbook.xml",
        },
    )

    libro = ET.Element(f"{{{NS}}}workbook")
    hojas = ET.SubElement(libro, f"{{{NS}}}sheets")
    ET.SubElement(
        hojas,
        f"{{{NS}}}sheet",
        {"name": "Registros", "sheetId": "1", f"{{{REL_NS}}}id": "rId1"},
    )

    relaciones_libro = ET.Element(f"{{{PKG_REL_NS}}}Relationships")
    ET.SubElement(
        relaciones_libro,
        f"{{{PKG_REL_NS}}}Relationship",
        {
            "Id": "rId1",
            "Type": f"{REL_NS}/worksheet",
            "Target": "worksheets/sheet1.xml",
        },
    )

    hoja = ET.Element(f"{{{NS}}}worksheet")
    dimension = ET.SubElement(hoja, f"{{{NS}}}dimension")
    dimension.set("ref", f"A1:{_columnas(len(CAMPOS))}{len(filas)}")
    datos = ET.SubElement(hoja, f"{{{NS}}}sheetData")
    for numero_fila, valores in enumerate(filas, start=1):
        fila = ET.SubElement(datos, f"{{{NS}}}row", {"r": str(numero_fila)})
        for numero_columna, valor in enumerate(valores, start=1):
            celda = ET.SubElement(
                fila,
                f"{{{NS}}}c",
                {"r": f"{_columnas(numero_columna)}{numero_fila}", "t": "inlineStr"},
            )
            texto = ET.SubElement(ET.SubElement(celda, f"{{{NS}}}is"), f"{{{NS}}}t")
            texto.set(f"{{{XML_NS}}}space", "preserve")
            texto.text = valor

    contenido = {
        "[Content_Types].xml": tipos,
        "_rels/.rels": relaciones_paquete,
        "xl/workbook.xml": libro,
        "xl/_rels/workbook.xml.rels": relaciones_libro,
        "xl/worksheets/sheet1.xml": hoja,
    }
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as libro_zip:
        for nombre, raiz in contenido.items():
            libro_zip.writestr(
                nombre,
                ET.tostring(raiz, encoding="utf-8", xml_declaration=True),
            )


def guardar_registro(registro: dict[str, str], archivo: Path = ARCHIVO) -> None:
    with _lock:
        filas = (
            _leer_filas(archivo)
            if archivo.exists()
            else [[nombre for nombre, _ in CAMPOS]]
        )
        filas.append([registro[campo] for _, campo in CAMPOS])
        archivo.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporal = tempfile.mkstemp(
            prefix=f".{archivo.name}.", suffix=".tmp", dir=archivo.parent
        )
        os.close(descriptor)
        try:
            _generar_xlsx(filas, Path(temporal))
            os.replace(temporal, archivo)
        finally:
            if os.path.exists(temporal):
                os.unlink(temporal)
