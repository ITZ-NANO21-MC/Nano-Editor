"""Explicaciones dinámicas para fallos detectados en la terminal."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

from ai.bug_detector import BugDetection

_MODULE_NAME_RE = re.compile(r"Falta el módulo\s+([^\s]+)")


@dataclass(frozen=True)
class BugExplanation:
    title: str
    cause: str
    actions: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "cause": self.cause,
            "actions": list(self.actions),
        }

    def to_text(self) -> str:
        lines = [f"**{self.title}**", f"Causa: {self.cause}", "Acciones sugeridas:"]
        lines.extend(f"- {action}" for action in self.actions)
        return "\n".join(lines)


def explain_bug(bug: BugDetection) -> BugExplanation:
    location = ""
    if bug.file:
        location = f" en {bug.file}"
        if bug.line:
            location += f":{bug.line}"

    if bug.kind == "missing_dependency":
        match = _MODULE_NAME_RE.search(bug.message)
        module = match.group(1) if match else "el módulo indicado"
        return BugExplanation(
            title="Dependencia no disponible",
            cause=f"El código intenta usar {module}, pero no está instalado en el entorno{location}.",
            actions=[
                f"Instalar {module} con el gestor de paquetes del proyecto.",
                "Añadir la dependencia a requirements.txt o al fichero de dependencias equivalente.",
                "Verificar que el intérprete usado sea el del entorno correcto.",
            ],
        )

    if bug.kind == "missing_file":
        return BugExplanation(
            title="Archivo no encontrado",
            cause=f"La operación requiere un archivo que no existe{location}.",
            actions=[
                "Comprobar la ruta y el directorio de trabajo actual.",
                "Crear el archivo o corregir la referencia antes de repetir el comando.",
            ],
        )

    if bug.kind == "syntax_error":
        return BugExplanation(
            title="Error de sintaxis",
            cause=f"El parser no pudo interpretar el código{location}: {bug.message}.",
            actions=[
                f"Revisar la línea {bug.line}." if bug.line else "Revisar el fragmento señalado.",
                "Comprobar paréntesis, comillas e indentación.",
                "Volver a ejecutar el comando tras corregir el código.",
            ],
        )

    if bug.kind == "test_failure":
        return BugExplanation(
            title="Falló una prueba",
            cause=f"La prueba {bug.file} no pasó: {bug.message}.",
            actions=[
                "Ejecutar la prueba de forma aislada para ver el traceback completo.",
                "Comparar el resultado obtenido con el esperado.",
                "Corregir el código o la prueba y volver a ejecutarla.",
            ],
        )

    if bug.kind == "permission_error":
        return BugExplanation(
            title="Permiso denegado",
            cause=f"El proceso no tiene permisos para la operación{location}.",
            actions=[
                "Verificar permisos del archivo o directorio.",
                "Ejecutar la operación desde un directorio con permisos válidos.",
            ],
        )

    if bug.kind == "dependency_error":
        return BugExplanation(
            title="Error de dependencias del gestor de paquetes",
            cause=f"El gestor de paquetes informó: {bug.message}.",
            actions=[
                "Revisar el nombre y la versión de la dependencia.",
                "Actualizar el lockfile o la caché del gestor.",
            ],
        )

    if bug.kind == "git_error":
        return BugExplanation(
            title="Error de Git",
            cause=f"Git informó: {bug.message}.",
            actions=[
                "Verificar el repositorio, la rama y el remoto configurado.",
                "Revisar el estado con `git status` antes de repetir la operación.",
            ],
        )

    if bug.kind == "runtime_error":
        return BugExplanation(
            title="Error en tiempo de ejecución",
            cause=f"El programa lanzó {bug.message}{location}.",
            actions=[
                f"Revisar el código en {bug.file}:{bug.line}." if bug.file and bug.line else "Revisar el fragmento señalado en el traceback.",
                "Leer las líneas superiores del traceback para identificar la llamada que originó el error.",
                "Corregir el valor o la operación que provocó la excepción y volver a ejecutar.",
            ],
        )

    return BugExplanation(
        title="Error detectado en la terminal",
        cause=f"{bug.message}{location}.",
        actions=[
            "Leer el mensaje completo de la salida.",
            "Corregir la causa señalada y volver a ejecutar el comando.",
        ],
    )
