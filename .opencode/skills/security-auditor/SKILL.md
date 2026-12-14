---
name: security-auditor
description: Realiza auditorías de seguridad en código, identificando vulnerabilidades OWASP Top 10, problemas de configuración y prácticas inseguras específicas del stack (Python, JavaScript, ML).
---

# Security Auditor

## 🎯 Cuándo usar esta skill
- Antes de desplegar a producción.
- Cuando se incorpora nueva funcionalidad crítica.
- Para revisiones periódicas de seguridad.
- Como parte de la fase 4B del flujo SDD.

## 🏗️ Metodología de Auditoría

### 1. Análisis estático (SAST)
Revisa el código en busca de:
- **Inyecciones**: SQL, NoSQL, Command, LDAP.
- **XSS (Cross-Site Scripting)**: Verificar sanitización de entradas de usuario.
- **CSRF**: Tokens y validación de origen.
- **Autenticación y sesión**: JWT sin firma, tokens en URL, cookies inseguras.
- **Autorización**: Falta de controles de acceso en endpoints.
- **Manejo de errores**: Exposición de stack traces, información interna.
- **Criptografía**: Uso de algoritmos obsoletos (MD5, SHA1), claves duras.
- **Dependencias**: Versiones con vulnerabilidades conocidas.

### 2. Configuración y entorno
- **CORS**: Políticas demasiado permisivas (`*`).
- **Headers de seguridad**: Falta de `X-Content-Type-Options`, `Content-Security-Policy`, etc.
- **Variables de entorno**: Exposición de secretos en código.
- **Logs**: Información sensible en logs (contraseñas, tokens).

### 3. Específico por stack

#### Python (FastAPI/Flask)
- Uso de `eval()` o `exec()`.
- `pickle` en datos no confiables.
- SQLAlchemy ORM: inyecciones mediante `text()`.
- Validación de datos con Pydantic.

#### JavaScript/TypeScript (React/Next.js)
- `dangerouslySetInnerHTML` sin sanitización.
- Exposición de API keys en `env` del cliente.
- Dependencias con vulnerabilidades (npm audit).
- SSR: filtración de datos sensibles.

#### ML (TensorFlow)
- Carga de modelos desde fuentes no confiables (`pickle`).
- Preprocesamiento que permite ataques adversariales.
- Overfitting que expone datos de entrenamiento.

### 4. Salida del informe
Estructura la auditoría en:

| Categoría | Vulnerabilidad | Archivo | Línea | Severidad | Recomendación |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Inyección | SQLi | `routes/user.py` | 42 | CRÍTICA | Usar parámetros o consultas preparadas. |

**Puntuación de riesgo**: CRÍTICA > ALTA > MEDIA > BAJA.

### 5. Priorización
- Las vulnerabilidades CRÍTICAS deben ser parcheadas antes de cualquier otro cambio.
- Las ALTAS requieren planificación inmediata.
- Las MEDIAS pueden ser incluidas en el próximo sprint.
- Las BAJAS son de mejora continua.

## 📤 Formato de salida
1. Resumen ejecutivo (1 párrafo de 3 líneas).
2. Tabla de vulnerabilidades.
3. Código parcheado para las CRÍTICAS y ALTAS (archivos completos).
4. Recomendaciones generales (3 puntos).

## 🚫 Prohibido
- Ignorar vulnerabilidades por falta de tiempo.
- Aceptar "está bien" sin evidencia.
- Asumir que el entorno de desarrollo es seguro para producción.
- Pasar por alto dependencias de terceros.
