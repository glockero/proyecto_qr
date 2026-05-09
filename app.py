import os
import sqlite3
import requests
import socket
from flask import Flask, render_template, request, jsonify
from config import (
    TELEGRAM_ENABLED,
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID_GASTRONOMIA,
    TELEGRAM_CHAT_ID_TECNICA,
    TELEGRAM_CHAT_ID_PROMOCION
)

app = Flask(__name__)
DB_FILE = 'sala_bingo.sqlite'

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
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
    ''')
    conn.commit()
    conn.close()

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # no necesita ser alcanzable
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

def validar_solicitud(data):
    campos_requeridos = ['uid', 'tipo_asistencia']
    for campo in campos_requeridos:
        if campo not in data or not data[campo]:
            return False, f"Falta el campo obligatorio: {campo}"
    
    tipos_validos = ['GASTRONOMÍA', 'TÉCNICA', 'PROMOCIÓN']
    if data['tipo_asistencia'] not in tipos_validos:
        return False, "Tipo de asistencia inválido"
        
    return True, ""

def get_telegram_chat_id(tipo_asistencia):
    if tipo_asistencia == "GASTRONOMÍA":
        return TELEGRAM_CHAT_ID_GASTRONOMIA
    elif tipo_asistencia == "TÉCNICA":
        return TELEGRAM_CHAT_ID_TECNICA
    elif tipo_asistencia == "PROMOCIÓN":
        return TELEGRAM_CHAT_ID_PROMOCION
    return None

def enviar_mensaje_telegram(solicitud, id_solicitud):
    if not TELEGRAM_ENABLED:
        print("Telegram desactivado. Mensaje no enviado.")
        return None, None

    chat_id = get_telegram_chat_id(solicitud['tipo_asistencia'])
    if not chat_id or chat_id == "PEGAR_CHAT_ID_GRUPO_GASTRONOMIA" or "PEGAR_CHAT_ID" in chat_id:
        print(f"Chat ID para {solicitud['tipo_asistencia']} no configurado correctamente. Mensaje no enviado.")
        return None, None

    texto_mensaje = f"""🛎 NUEVA SOLICITUD #{id_solicitud}

Tipo: {solicitud['tipo_asistencia']}
Estado: PENDIENTE

UID: {solicitud.get('uid', 'N/A')}
Zona: {solicitud.get('zona', 'N/A')}
Sector: {solicitud.get('sector', 'N/A')}
VIP: {solicitud.get('vip', 'N/A')}
Marca: {solicitud.get('marca', 'N/A')}
Modelo: {solicitud.get('modelo', 'N/A')}
Theme: {solicitud.get('theme', 'N/A')}
"""

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    
    botones = {
        "inline_keyboard": [
            [
                {"text": "✅ Tomar", "callback_data": f"tomar:{id_solicitud}"},
                {"text": "🚶 En camino", "callback_data": f"en_camino:{id_solicitud}"}
            ],
            [
                {"text": "✅ Resuelto", "callback_data": f"resuelto:{id_solicitud}"},
                {"text": "❌ Cancelar", "callback_data": f"cancelar:{id_solicitud}"}
            ]
        ]
    }

    payload = {
        "chat_id": chat_id,
        "text": texto_mensaje,
        "reply_markup": botones
    }

    try:
        response = requests.post(url, json=payload, timeout=5)
        response.raise_for_status()
        data = response.json()
        if data.get("ok"):
            message_id = data["result"]["message_id"]
            return str(chat_id), str(message_id)
        else:
            print(f"Error de Telegram: {data.get('description')}")
            return None, None
    except Exception as e:
        print(f"Error enviando a Telegram: {e}")
        return None, None

def actualizar_estado_solicitud(id_solicitud, nuevo_estado, respuesta=None):
    estados_validos = ['PENDIENTE', 'TOMADA', 'EN_CAMINO', 'RESUELTA', 'CANCELADA']
    if nuevo_estado not in estados_validos:
        return False
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        if respuesta:
            cursor.execute('''
                UPDATE solicitudes_asistencia 
                SET estado = ?, fecha_actualizacion = CURRENT_TIMESTAMP, respuesta_telegram = ?
                WHERE id = ?
            ''', (nuevo_estado, respuesta, id_solicitud))
        else:
            cursor.execute('''
                UPDATE solicitudes_asistencia 
                SET estado = ?, fecha_actualizacion = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (nuevo_estado, id_solicitud))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error actualizando DB: {e}")
        return False
    finally:
        conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/solicitudes')
def solicitudes():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM solicitudes_asistencia 
        ORDER BY fecha DESC
    ''')
    filas = cursor.fetchall()
    conn.close()
    return render_template('solicitudes.html', solicitudes=filas)

@app.route('/procesar_solicitud', methods=['POST'])
def procesar_solicitud():
    data = request.json
    if not data:
        return jsonify({"success": False, "message": "No se recibieron datos"}), 400

    es_valido, mensaje_error = validar_solicitud(data)
    if not es_valido:
        return jsonify({"success": False, "message": mensaje_error}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO solicitudes_asistencia (
                uid, zona, sector, vip, marca, modelo, theme, tipo_asistencia
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('uid'), data.get('zona'), data.get('sector'), data.get('vip'),
            data.get('marca'), data.get('modelo'), data.get('theme'), data.get('tipo_asistencia')
        ))
        conn.commit()
        id_solicitud = cursor.lastrowid
        
        # Enviar a Telegram
        tg_chat_id, tg_msg_id = enviar_mensaje_telegram(data, id_solicitud)
        
        # Actualizar IDs de Telegram si fue exitoso
        if tg_chat_id and tg_msg_id:
            cursor.execute('''
                UPDATE solicitudes_asistencia
                SET telegram_chat_id = ?, telegram_message_id = ?
                WHERE id = ?
            ''', (tg_chat_id, tg_msg_id, id_solicitud))
            conn.commit()

        return jsonify({
            "success": True, 
            "message": "Solicitud registrada correctamente", 
            "id": id_solicitud
        })
    except Exception as e:
        print(f"Error guardando solicitud: {e}")
        return jsonify({"success": False, "message": "Error interno del servidor"}), 500
    finally:
        conn.close()

@app.route('/actualizar_estado', methods=['POST'])
def actualizar_estado():
    data = request.json
    if not data or 'id' not in data or 'estado' not in data:
        return jsonify({"success": False, "message": "Datos incompletos"}), 400
        
    id_solicitud = data['id']
    nuevo_estado = data['estado']
    
    if actualizar_estado_solicitud(id_solicitud, nuevo_estado):
        return jsonify({"success": True, "message": "Estado actualizado correctamente"})
    else:
        return jsonify({"success": False, "message": "Error al actualizar el estado"}), 400

# Ruta webhook preparada para el futuro
@app.route('/telegram_webhook', methods=['POST'])
def telegram_webhook():
    data = request.json
    if not data or "callback_query" not in data:
        return jsonify({"ok": True})
        
    callback_query = data["callback_query"]
    callback_data = callback_query.get("data", "")
    callback_id = callback_query.get("id")
    user = callback_query.get("from", {})
    user_name = user.get("first_name", "") + " " + user.get("last_name", "")
    user_name = user_name.strip() or user.get("username", "Usuario")
    
    if ":" in callback_data:
        accion, id_sol_str = callback_data.split(":", 1)
        id_solicitud = int(id_sol_str)
        
        mapa_estados = {
            "tomar": "TOMADA",
            "en_camino": "EN_CAMINO",
            "resuelto": "RESUELTA",
            "cancelar": "CANCELADA"
        }
        
        if accion in mapa_estados:
            nuevo_estado = mapa_estados[accion]
            actualizado = actualizar_estado_solicitud(id_solicitud, nuevo_estado, respuesta=user_name)
            
            # Responder al callback para quitar el "cargando"
            if TELEGRAM_BOT_TOKEN and "PEGAR_" not in TELEGRAM_BOT_TOKEN:
                requests.post(f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/answerCallbackQuery", json={
                    "callback_query_id": callback_id,
                    "text": f"Estado cambiado a {nuevo_estado}"
                })
                
                # Opcional: Actualizar el mensaje original en Telegram aquí (editar mensaje)
                # Requiere obtener los datos de la DB para redibujar o quitar botones
                
    return jsonify({"ok": True})

if __name__ == '__main__':
    init_db()
    local_ip = get_local_ip()
    
    print("="*60)
    print("INICIANDO SERVIDOR FLASK (MODO DESARROLLO/LOCAL)")
    print("="*60)
    print("Para poder usar la cámara en tu celular, debes acceder por HTTPS.")
    print(f"Abre en el navegador de tu PC: https://127.0.0.1:5000")
    print(f"Abre en el navegador de tu CELULAR: https://{local_ip}:5000")
    print("-" * 60)
    print("IMPORTANTE (PARA EL CELULAR):")
    print("1. El celular y la PC deben estar en la misma red WiFi.")
    print("2. El firewall de Windows debe permitir conexiones entrantes (Red Privada).")
    print("3. Como usamos un certificado autogenerado ('adhoc'), el navegador")
    print("   mostrará una advertencia de seguridad ('La conexión no es privada').")
    print("   Debes presionar en 'Configuración Avanzada' y luego")
    print(f"   'Continuar a {local_ip} (no seguro)'.")
    print("   ¡ESTO ES OBLIGATORIO PARA QUE FUNCIONE EL ESCÁNER QR EN EL CELULAR!")
    print("="*60)
    
    # Arrancar con adhoc para generar HTTPS y permitir acceso a cámara en móviles
    app.run(host='0.0.0.0', port=5000, debug=True, ssl_context='adhoc')
