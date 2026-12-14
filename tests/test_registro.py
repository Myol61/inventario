import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from inventario.lectura import leer_datos_qr
from inventario.registro import CAMPOS, guardar_registro


class LecturaQrTests(unittest.TestCase):
    def test_parsea_seis_campos_y_conserva_ceros_iniciales(self):
        self.assertEqual(
            leer_datos_qr("001, Producto, 02, L-3, M1, 0004"),
            {
                "codigo": "001",
                "nombre": "Producto",
                "cantidad": "02",
                "lote": "L-3",
                "maquina": "M1",
                "consecutivo": "0004",
            },
        )

    def test_rechaza_numero_incorrecto_o_campos_vacios(self):
        for contenido in ("uno,dos", "a,b,c,d,e,"):
            with self.subTest(contenido=contenido), self.assertRaises(ValueError):
                leer_datos_qr(contenido)


class RegistroExcelTests(unittest.TestCase):
    def test_guarda_registros_consecutivos_como_texto_en_xlsx(self):
        registro = {
            "codigo": "=1+1",
            "nombre": "Producto",
            "cantidad": "02",
            "lote": "L-1",
            "maquina": "M1",
            "consecutivo": "0003",
        }
        with tempfile.TemporaryDirectory() as directorio:
            archivo = Path(directorio) / "registros.xlsx"
            guardar_registro(registro, archivo)
            guardar_registro(registro, archivo)

            with zipfile.ZipFile(archivo) as libro:
                hoja = ET.fromstring(libro.read("xl/worksheets/sheet1.xml"))

            ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
            filas = hoja.findall(f".//{ns}sheetData/{ns}row")
            self.assertEqual(len(filas), 3)
            self.assertEqual(
                [celda.get("t") for celda in filas[1].findall(f"{ns}c")],
                ["inlineStr"] * len(CAMPOS),
            )
            textos = [
                celda.find(f"{ns}is/{ns}t").text
                for celda in filas[1].findall(f"{ns}c")
            ]
            self.assertEqual(textos, ["=1+1", "Producto", "02", "L-1", "M1", "0003"])


if __name__ == "__main__":
    unittest.main()
