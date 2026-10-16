#!/bin/bash

# Ejecutar desde la raíz del proyecto (independiente del CWD)
cd "$(dirname "$0")/.." || exit 1

# Activar el entorno virtual (si existe)
if [ -f /home/nano/Documentos/env/bin/activate ]; then
    source /home/nano/Documentos/env/bin/activate
fi

# NanoEditor - Main launcher
python3 main.py
