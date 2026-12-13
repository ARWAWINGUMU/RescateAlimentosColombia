"""Contrasta invariantes V3 en dos copias locales sin conexión a PostgreSQL."""

import io
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RES = Path("tests/reservations_logistics")
NUEVA = RES / "test_integridad_v3.py"
NODOS = [
    str(NUEVA.as_posix()),
    *[
        f"{RES.as_posix()}/test_service.py::test_{caso}"
        for caso in (
            "autorizacion_precede_al_compromiso",
            "solo_las_organizaciones_titulares_pueden_recoger_y_confirmar",
            "codigo_de_otra_reserva_no_modifica_ninguna",
            "concurrencia_no_sobrevende",
            "fallo_en_evento_de_recogida_permite_reintentar_sin_duplica_faltante",
            "recogida_en_el_instante_de_expiracion_no_consume_inventario",
        )
    ],
]


def ejecutar(raiz):
    env = {**os.environ, "PYTHONPATH": str(raiz / "src")}
    env.pop("DATABASE_URL", None)
    comando = [sys.executable, "-m", "pytest", "-v", "--tb=no", "--disable-warnings", *NODOS]
    resultado = subprocess.run(
        comando, cwd=raiz, env=env, text=True, capture_output=True, timeout=90
    )
    filas = [x for x in resultado.stdout.splitlines() if " PASSED" in x]
    if resultado.returncode or len(filas) != len(NODOS):
        raise RuntimeError("Revisar fallos u omisiones en la selección V3")
    return filas + [resultado.stdout.strip().splitlines()[-1]]


if __name__ == "__main__":
    evidencia = []
    with tempfile.TemporaryDirectory() as tmp:
        destino = Path(tmp)
        archivo = subprocess.check_output(
            ["git", "archive", "--format=zip", "19d098d", "src", "tests", "pyproject.toml"],
            cwd=RAIZ,
        )
        with zipfile.ZipFile(io.BytesIO(archivo)) as z:
            z.extractall(destino)
        (destino / NUEVA).write_bytes((RAIZ / NUEVA).read_bytes())
        for nombre, raiz in [("19d098d + prueba V3", destino), ("Worktree local", RAIZ)]:
            evidencia.extend([nombre, *ejecutar(raiz), ""])
    salida = "\n".join(evidencia)
    (RAIZ / "evals/reports/v3-res.txt").write_text(salida, encoding="utf8")
    print(salida)
