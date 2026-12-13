"""Restricciones comunes para entradas HTTP, sin modificar los valores recibidos."""

from typing import Annotated

from pydantic import StringConstraints

PATRON_LINEA = r"^[^\x00-\x1F\x7F-\x9F]+$"
PATRON_LIBRE = r"^[^\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]+$"

TextoLinea = Annotated[str, StringConstraints(min_length=1, max_length=255, pattern=PATRON_LINEA)]
TextoLargo = Annotated[str, StringConstraints(min_length=1, max_length=2048, pattern=PATRON_LIBRE)]
Referencia = Annotated[str, StringConstraints(min_length=1, max_length=2048, pattern=PATRON_LINEA)]
# Se conserva el tratamiento de credencial inexistente para correo vacío en login.
CorreoSesion = Annotated[
    str, StringConstraints(max_length=255, pattern=r"^[^\x00-\x1F\x7F-\x9F]*$")
]
