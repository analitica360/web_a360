import os
import re
import hashlib
from datetime import datetime, timedelta, timezone
from functools import wraps

import bcrypt
import jwt
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from db import get_connection

load_dotenv()

app = Flask(__name__)

# Clave secreta para JWT (obligatoria en producción)
JWT_SECRET = os.getenv("JWT_SECRET_KEY")
if not JWT_SECRET:
    raise RuntimeError("Falta la variable de entorno JWT_SECRET_KEY")

# CORS: solo permite peticiones desde tu dominio de Cloudflare Pages (y localhost en desarrollo)
allowed_origin = os.getenv("ALLOWED_ORIGIN", "http://localhost:5500")
CORS(app, resources={r"/api/*": {"origins": [allowed_origin, "http://localhost:5500", "http://127.0.0.1:5500"]}})

# Protección contra spam y fuerza bruta (límite de peticiones por IP)
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=["100 per hour"],
    storage_uri="memory://",
)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ESTADOS_VALIDOS = {"nuevo", "contactado", "cotizado", "cerrado", "descartado"}


# ------------------------------------------------------------
# Helpers de seguridad
# ------------------------------------------------------------
def hash_ip(ip: str) -> str:
    """Hashea la IP para guardar control anti-spam sin exponer IPs en texto plano."""
    salt = os.getenv("JWT_SECRET_KEY", "analitica360")
    return hashlib.sha256(f"{ip}:{salt}".encode("utf-8")).hexdigest()[:32]


def generar_token(user_id: int, email: str, rol: str) -> str:
    payload = {
        "sub": str(user_id),
        "email": email,
        "rol": rol,
        "exp": datetime.now(timezone.utc) + timedelta(hours=8),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def requiere_admin(f):
    """Decorador que verifica JWT válido y rol == 'admin'."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "No autorizado. Falta token."}), 401
        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            if payload.get("rol") != "admin":
                return jsonify({"error": "Permisos insuficientes."}), 403
            request.admin_user = payload
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "La sesión expiró. Vuelve a iniciar sesión."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Token inválido."}), 401
        return f(*args, **kwargs)
    return decorated


# ------------------------------------------------------------
# Rutas públicas (Visitantes)
# ------------------------------------------------------------
@app.route("/api/health", methods=["GET"])
def health():
    """Verifica que la API y la base de datos estén activas."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
        return jsonify({"status": "ok", "servicio": "Analitica360 API"}), 200
    except Exception:
        return jsonify({"status": "error", "detalle": "No hay conexión a la base de datos"}), 500


@app.route("/api/proyectos", methods=["GET"])
def listar_proyectos():
    """Devuelve el portafolio público activo."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, titulo, categoria, descripcion, sitio_url, imagen_url, destacado, orden
                FROM proyectos
                WHERE activo = TRUE
                ORDER BY destacado DESC, orden ASC, id DESC;
                """
            )
            proyectos = cur.fetchall()
    return jsonify(proyectos), 200


@app.route("/api/encuestas", methods=["POST"])
@limiter.limit("5 per 10 minutes")
def crear_encuesta():
    """Recibe y valida la encuesta/diagnóstico del visitante."""
    data = request.get_json(silent=True) or {}

    # 1. Filtro anti-spam (Honeypot): si un bot llena este campo oculto, se descarta en silencio
    if data.get("website_confirm"):
        return jsonify({"mensaje": "Encuesta recibida."}), 201

    # 2. Validación estricta en servidor
    nombre = str(data.get("nombre_cliente", "")).strip()
    negocio = str(data.get("negocio", "")).strip()[:150]
    whatsapp = str(data.get("telefono_whatsapp", "")).strip()
    correo = str(data.get("correo", "")).strip().lower()
    tipo_proyecto = str(data.get("tipo_proyecto", "")).strip()[:80]
    requiere_pagos = bool(data.get("requiere_pagos", False))
    requiere_whatsapp = bool(data.get("requiere_whatsapp", True))
    tiene_dominio_logo = str(data.get("tiene_dominio_logo", "No")).strip()[:40]
    secciones = str(data.get("secciones_estimadas", "")).strip()[:40]
    plazo = str(data.get("plazo_deseado", "")).strip()[:50]
    presupuesto = str(data.get("presupuesto_aprox", "")).strip()[:60]
    notas = str(data.get("notas_adicionales", "")).strip()[:1000]

    if len(nombre) < 2 or len(nombre) > 120:
        return jsonify({"error": "Por favor ingresa tu nombre (mínimo 2 caracteres)."}), 400
    if len(re.sub(r"\D", "", whatsapp)) < 10:
        return jsonify({"error": "Ingresa un número de WhatsApp válido de al menos 10 dígitos."}), 400
    if correo and not EMAIL_REGEX.match(correo):
        return jsonify({"error": "El formato del correo electrónico no es válido."}), 400
    if not tipo_proyecto:
        return jsonify({"error": "Selecciona el tipo de proyecto que necesitas."}), 400

    ip_hasheada = hash_ip(get_remote_address())

    # 3. Inserción parametrizada (cero riesgo de inyección SQL)
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO encuestas (
                    nombre_cliente, negocio, telefono_whatsapp, correo,
                    tipo_proyecto, requiere_pagos, requiere_whatsapp,
                    tiene_dominio_logo, secciones_estimadas, plazo_deseado,
                    presupuesto_aprox, notas_adicionales, ip_origen
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (
                    nombre, negocio or None, whatsapp, correo or None,
                    tipo_proyecto, requiere_pagos, requiere_whatsapp,
                    tiene_dominio_logo, secciones or None, plazo or None,
                    presupuesto or None, notas or None, ip_hasheada,
                ),
            )
            nuevo_id = cur.fetchone()["id"]
        conn.commit()

    return jsonify({"mensaje": "¡Gracias! Recibimos tu diagnóstico y te contactaremos pronto.", "id": nuevo_id}), 201


# ------------------------------------------------------------
# Autenticación (Solo Administrador)
# ------------------------------------------------------------
@app.route("/api/auth/login", methods=["POST"])
@limiter.limit("10 per 15 minutes")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"error": "Correo y contraseña requeridos."}), 400

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, email, password_hash, rol FROM usuarios_admin WHERE email = %s;",
                (email,),
            )
            user = cur.fetchone()

    if not user or not bcrypt.checkpw(password.encode("utf-8"), user["password_hash"].encode("utf-8")):
        return jsonify({"error": "Credenciales incorrectas."}), 401

    token = generar_token(user["id"], user["email"], user["rol"])
    return jsonify({"token": token, "email": user["email"], "rol": user["rol"]}), 200


# ------------------------------------------------------------
# Rutas privadas (Administrador)
# ------------------------------------------------------------
@app.route("/api/admin/encuestas", methods=["GET"])
@requiere_admin
def admin_listar_encuestas():
    estado = request.args.get("estado", "").strip().lower()
    with get_connection() as conn:
        with conn.cursor() as cur:
            if estado in ESTADOS_VALIDOS:
                cur.execute(
                    "SELECT * FROM encuestas WHERE estado = %s ORDER BY creado_en DESC;",
                    (estado,),
                )
            else:
                cur.execute("SELECT * FROM encuestas ORDER BY creado_en DESC;")
            encuestas = cur.fetchall()
    return jsonify(encuestas), 200


@app.route("/api/admin/encuestas/<int:encuesta_id>/estado", methods=["PATCH"])
@requiere_admin
def admin_actualizar_estado(encuesta_id: int):
    data = request.get_json(silent=True) or {}
    nuevo_estado = str(data.get("estado", "")).strip().lower()
    if nuevo_estado not in ESTADOS_VALIDOS:
        return jsonify({"error": f"Estado inválido. Usa: {', '.join(sorted(ESTADOS_VALIDOS))}"}), 400

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE encuestas SET estado = %s WHERE id = %s RETURNING id, estado;",
                (nuevo_estado, encuesta_id),
            )
            fila = cur.fetchone()
        conn.commit()

    if not fila:
        return jsonify({"error": "Encuesta no encontrada."}), 404
    return jsonify(fila), 200


@app.route("/api/admin/proyectos", methods=["POST"])
@requiere_admin
def admin_crear_proyecto():
    data = request.get_json(silent=True) or {}
    titulo = str(data.get("titulo", "")).strip()[:120]
    categoria = str(data.get("categoria", "")).strip()[:60]
    descripcion = str(data.get("descripcion", "")).strip()
    sitio_url = str(data.get("sitio_url", "")).strip()[:255]
    imagen_url = str(data.get("imagen_url", "")).strip()[:255] or None
    destacado = bool(data.get("destacado", False))
    orden = int(data.get("orden", 1))

    if not titulo or not categoria or not descripcion or not sitio_url.startswith(("http://", "https://")):
        return jsonify({"error": "Revisa título, categoría, descripción y que la URL empiece con https://"}), 400

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO proyectos (titulo, categoria, descripcion, sitio_url, imagen_url, destacado, orden)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING *;
                """,
                (titulo, categoria, descripcion, sitio_url, imagen_url, destacado, orden),
            )
            proyecto = cur.fetchone()
        conn.commit()
    return jsonify(proyecto), 201


@app.route("/api/admin/proyectos/<int:proyecto_id>", methods=["DELETE"])
@requiere_admin
def admin_eliminar_proyecto(proyecto_id: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM proyectos WHERE id = %s RETURNING id;", (proyecto_id,))
            borrado = cur.fetchone()
        conn.commit()
    if not borrado:
        return jsonify({"error": "Proyecto no encontrado."}), 404
    return jsonify({"mensaje": "Proyecto eliminado.", "id": proyecto_id}), 200


if __name__ == "__main__":
    # Solo para pruebas locales
    app.run(host="127.0.0.1", port=5000, debug=True)