import os
import sqlite3
from datetime import datetime

import requests
from flask import Flask, jsonify, render_template, request

from config import (
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID_GASTRONOMIA,
    TELEGRAM_CHAT_ID_PROMOCION,
    TELEGRAM_CHAT_ID_TECNICA,
    TELEGRAM_ENABLED,
)


app = Flask(__name__)

DB_PATH = os.path.join(app.root_path, "sala_bingo.sqlite")

TIPOS_ASISTENCIA = {"GASTRONOMÍA", "TÉCNICA", "PROMOCIÓN"}
ESTADOS_VALIDOS = {"PENDIENTE", "TOMADA", "EN_CAMINO", "RESUELTA", "CANCELADA"}
ACCIONES_TELEGRAM = {
    "tomar": "TOMADA",
    "en_camino": "EN_CAMINO",
    "resuelto": "RESUELTA",
    "cancelar": "CANCELADA",
}


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = None
    try:
        conn = get_db_connection()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS solicitudes_asistencia (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uid TEXT NOT NULL,
                zona TEXT,
                sector TEXT,
                vip TEXT,
                marca TEXT,
                modelo TEXT,
                theme TEXT,
                tipo_asistencia TEXT NOT NULL,
                estado TEXT DEFAULT 'PENDIENTE',
                respuesta_telegram TEXT,
                telegram_chat_id TEXT,
                telegram_message_id TEXT,
                fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
                fecha_actualizacion DATETIME
            )
            """
        )
        conn.commit()
    except sqlite3.Error as exc:
        print(f"Error inicializando SQLite: {exc}")
        raise
    finally:
        if conn:
            conn.close()


def limpiar_texto(valor, max_length=200):
    if valor is None:
        return ""
    texto = str(valor).strip()
    return texto[:max_length]


def validar_solicitud(data):
    if not isinstance(data, dict):
        return False, "El cuerpo de la solicitud debe ser JSON", None

    solicitud = {
        "uid": limpiar_texto(data.get("uid")),
        "zona": limpiar_texto(data.get("zona")),
        "sector": limpiar_texto(data.get("sector")),
        "vip": limpiar_texto(data.get("vip")),
        "marca": limpiar_texto(data.get("marca")),
        "modelo": limpiar_texto(data.get("modelo")),
        "theme": limpiar_texto(data.get("theme")),
        "tipo_asistencia": limpiar_texto(data.get("tipo_asistencia"), 50).upper(),
    }

    if not solicitud["uid"]:
        return False, "El campo uid es obligatorio", None

    if not solicitud["tipo_asistencia"]:
        return False, "El campo tipo_asistencia es obligatorio", None

    if solicitud["tipo_asistencia"] not in TIPOS_ASISTENCIA:
        return False, "Tipo de asistencia no válido", None

    return True, "OK", solicitud


def get_telegram_chat_id(tipo_asistencia):
    if tipo_asistencia == "GASTRONOMÍA":
        return TELEGRAM_CHAT_ID_GASTRONOMIA
    if tipo_asistencia == "TÉCNICA":
        return TELEGRAM_CHAT_ID_TECNICA
    if tipo_asistencia == "PROMOCIÓN":
        return TELEGRAM_CHAT_ID_PROMOCION
    return None


def telegram_configurado(chat_id):
    if not TELEGRAM_ENABLED:
        return False, "Telegram deshabilitado por TELEGRAM_ENABLED = False"
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "PEGAR_TOKEN_DEL_BOT":
        return False, "Telegram no configurado: falta TELEGRAM_BOT_TOKEN"
    if not chat_id or str(chat_id).startswith("PEGAR_CHAT_ID"):
        return False, "Telegram no configurado: falta chat_id del grupo"
    return True, "OK"


def formato_fecha(fecha):
    return fecha or datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def crear_texto_telegram(solicitud):
    return (
        f"🛎 NUEVA SOLICITUD #{solicitud['id']}\n\n"
        f"Tipo: {solicitud['tipo_asistencia']}\n"
        f"Estado: {solicitud['estado']}\n\n"
        f"UID: {solicitud['uid']}\n"
        f"Zona: {solicitud.get('zona') or '-'}\n"
        f"Sector: {solicitud.get('sector') or '-'}\n"
        f"VIP: {solicitud.get('vip') or '-'}\n"
        f"Marca: {solicitud.get('marca') or '-'}\n"
        f"Modelo: {solicitud.get('modelo') or '-'}\n"
        f"Theme: {solicitud.get('theme') or '-'}\n"
        f"Fecha: {formato_fecha(solicitud.get('fecha'))}"
    )


def crear_reply_markup(id_solicitud):
    return {
        "inline_keyboard": [
            [
                {"text": "✅ Tomar", "callback_data": f"tomar:{id_solicitud}"},
                {"text": "🚶 En camino", "callback_data": f"en_camino:{id_solicitud}"},
            ],
            [
                {"text": "✅ Resuelto", "callback_data": f"resuelto:{id_solicitud}"},
                {"text": "❌ Cancelar", "callback_data": f"cancelar:{id_solicitud}"},
            ],
        ]
    }


def enviar_mensaje_telegram(solicitud):
    chat_id = get_telegram_chat_id(solicitud["tipo_asistencia"])
    configurado, motivo = telegram_configurado(chat_id)
    if not configurado:
        print(motivo)
        return {"ok": False, "message": motivo}

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": crear_texto_telegram(solicitud),
        "reply_markup": crear_reply_markup(solicitud["id"]),
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        data = response.json()
        if not data.get("ok"):
            mensaje = data.get("description", "Telegram devolvió una respuesta no exitosa")
            print(f"Error enviando Telegram: {mensaje}")
            return {"ok": False, "message": mensaje}

        message = data.get("result", {})
        return {
            "ok": True,
            "chat_id": str(message.get("chat", {}).get("id", chat_id)),
            "message_id": str(message.get("message_id", "")),
        }
    except requests.RequestException as exc:
        print(f"Fallo enviando Telegram: {exc}")
        return {"ok": False, "message": str(exc)}


def actualizar_estado_solicitud(id_solicitud, nuevo_estado, respuesta=None):
    if nuevo_estado not in ESTADOS_VALIDOS:
        return False, "Estado no válido"

    conn = None
    try:
        conn = get_db_connection()
        existente = conn.execute(
            "SELECT id FROM solicitudes_asistencia WHERE id = ?", (id_solicitud,)
        ).fetchone()
        if not existente:
            return False, "Solicitud no encontrada"

        if respuesta is None:
            conn.execute(
                """
                UPDATE solicitudes_asistencia
                SET estado = ?, fecha_actualizacion = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (nuevo_estado, id_solicitud),
            )
        else:
            conn.execute(
                """
                UPDATE solicitudes_asistencia
                SET estado = ?, respuesta_telegram = ?, fecha_actualizacion = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (nuevo_estado, respuesta, id_solicitud),
            )
        conn.commit()
        return True, "Estado actualizado correctamente"
    except sqlite3.Error as exc:
        print(f"Error actualizando estado: {exc}")
        return False, "Error actualizando la solicitud"
    finally:
        if conn:
            conn.close()


def obtener_solicitud(id_solicitud):
    conn = None
    try:
        conn = get_db_connection()
        row = conn.execute(
            "SELECT * FROM solicitudes_asistencia WHERE id = ?", (id_solicitud,)
        ).fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        print(f"Error obteniendo solicitud: {exc}")
        return None
    finally:
        if conn:
            conn.close()


def telegram_post(method, payload):
    if not TELEGRAM_ENABLED or not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "PEGAR_TOKEN_DEL_BOT":
        print("Telegram no configurado: no se puede llamar a la API")
        return None

    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/{method}"
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        print(f"Error llamando a Telegram {method}: {exc}")
        return None


def nombre_usuario_telegram(user):
    partes = [user.get("first_name", ""), user.get("last_name", "")]
    nombre = " ".join([p for p in partes if p]).strip()
    if nombre:
        return nombre
    if user.get("username"):
        return f"@{user['username']}"
    return "Usuario Telegram"


def editar_mensaje_telegram(solicitud, mantener_botones=True):
    chat_id = solicitud.get("telegram_chat_id")
    message_id = solicitud.get("telegram_message_id")
    configurado, motivo = telegram_configurado(chat_id)
    if not configurado or not message_id:
        print(motivo)
        return

    payload = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": crear_texto_telegram(solicitud),
    }
    if mantener_botones:
        payload["reply_markup"] = crear_reply_markup(solicitud["id"])
    else:
        payload["reply_markup"] = {"inline_keyboard": []}

    telegram_post("editMessageText", payload)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/solicitudes")
def solicitudes():
    conn = None
    try:
        conn = get_db_connection()
        rows = conn.execute(
            """
            SELECT * FROM solicitudes_asistencia
            ORDER BY datetime(fecha) DESC, id DESC
            """
        ).fetchall()
        return render_template("solicitudes.html", solicitudes=rows, estados=sorted(ESTADOS_VALIDOS))
    except sqlite3.Error as exc:
        print(f"Error cargando solicitudes: {exc}")
        return render_template("solicitudes.html", solicitudes=[], estados=sorted(ESTADOS_VALIDOS))
    finally:
        if conn:
            conn.close()


@app.route("/procesar_solicitud", methods=["POST"])
def procesar_solicitud():
    data = request.get_json(silent=True)
    valida, mensaje, solicitud = validar_solicitud(data)
    if not valida:
        return jsonify({"success": False, "message": mensaje}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.execute(
            """
            INSERT INTO solicitudes_asistencia
            (uid, zona, sector, vip, marca, modelo, theme, tipo_asistencia, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDIENTE')
            """,
            (
                solicitud["uid"],
                solicitud["zona"],
                solicitud["sector"],
                solicitud["vip"],
                solicitud["marca"],
                solicitud["modelo"],
                solicitud["theme"],
                solicitud["tipo_asistencia"],
            ),
        )
        conn.commit()
        id_solicitud = cursor.lastrowid

        row = conn.execute(
            "SELECT * FROM solicitudes_asistencia WHERE id = ?", (id_solicitud,)
        ).fetchone()
        solicitud_guardada = dict(row)

        telegram_result = enviar_mensaje_telegram(solicitud_guardada)
        if telegram_result.get("ok"):
            conn.execute(
                """
                UPDATE solicitudes_asistencia
                SET telegram_chat_id = ?, telegram_message_id = ?
                WHERE id = ?
                """,
                (telegram_result["chat_id"], telegram_result["message_id"], id_solicitud),
            )
            conn.commit()

        return jsonify(
            {
                "success": True,
                "message": "Solicitud registrada correctamente",
                "id": id_solicitud,
            }
        )
    except sqlite3.Error as exc:
        print(f"Error guardando solicitud: {exc}")
        return jsonify({"success": False, "message": "Error guardando la solicitud"}), 500
    finally:
        if conn:
            conn.close()


@app.route("/actualizar_estado", methods=["POST"])
def actualizar_estado():
    data = request.get_json(silent=True) or {}
    try:
        id_solicitud = int(data.get("id", 0))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "ID no válido"}), 400

    estado = limpiar_texto(data.get("estado"), 30).upper()
    ok, mensaje = actualizar_estado_solicitud(id_solicitud, estado)
    status = 200 if ok else 400
    return jsonify({"success": ok, "message": mensaje}), status


@app.route("/telegram_webhook", methods=["POST"])
def telegram_webhook():
    update = request.get_json(silent=True) or {}
    callback = update.get("callback_query")
    if not callback:
        return jsonify({"ok": True})

    callback_id = callback.get("id")
    callback_data = callback.get("data", "")
    user = callback.get("from", {})

    try:
        accion, id_texto = callback_data.split(":", 1)
        id_solicitud = int(id_texto)
    except (ValueError, AttributeError):
        if callback_id:
            telegram_post("answerCallbackQuery", {"callback_query_id": callback_id, "text": "Acción no válida"})
        return jsonify({"ok": True})

    nuevo_estado = ACCIONES_TELEGRAM.get(accion)
    if not nuevo_estado:
        if callback_id:
            telegram_post("answerCallbackQuery", {"callback_query_id": callback_id, "text": "Acción no válida"})
        return jsonify({"ok": True})

    respuesta = nombre_usuario_telegram(user)
    ok, mensaje = actualizar_estado_solicitud(id_solicitud, nuevo_estado, respuesta)
    if callback_id:
        telegram_post("answerCallbackQuery", {"callback_query_id": callback_id, "text": mensaje})

    if ok:
        solicitud = obtener_solicitud(id_solicitud)
        if solicitud:
            mantener_botones = nuevo_estado not in {"RESUELTA", "CANCELADA"}
            editar_mensaje_telegram(solicitud, mantener_botones=mantener_botones)

    return jsonify({"ok": True})


def mostrar_instrucciones_inicio():
    print("=" * 72)
    print("Asistencia Bingo iniciado en modo desarrollo local con HTTPS adhoc")
    print("Abra desde la PC: https://127.0.0.1:5000")
    print("Abra desde el celular conectado a la misma WiFi: https://IP_DE_MI_PC:5000")
    print("Para obtener la IP local en Windows:")
    print("1. Abra CMD")
    print("2. Ejecute: ipconfig")
    print("3. Busque la Direccion IPv4 del adaptador WiFi o Ethernet")
    print("No use localhost desde el celular: apunta al propio celular, no a la PC")
    print("Si Windows Firewall pregunta, permita acceso en red privada")
    print("No exponga este servidor Flask de desarrollo directamente a internet")
    print("Con certificado adhoc, el navegador puede mostrar 'conexion no privada'")
    print("Entre por Configuracion avanzada y Continuar para habilitar la camara")
    print("=" * 72)


if __name__ == "__main__":
    init_db()
    mostrar_instrucciones_inicio()
    app.run(host="0.0.0.0", port=5000, debug=True, ssl_context="adhoc")
