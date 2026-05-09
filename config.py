# config.py

# ==============================================================================
# CONFIGURACIÓN DE TELEGRAM
# ==============================================================================

# Si TELEGRAM_ENABLED = False, el sistema debe guardar solicitudes sin intentar enviar Telegram.
TELEGRAM_ENABLED = True

# El bot se crea con BotFather en Telegram.
# El token se pega aquí.
TELEGRAM_BOT_TOKEN = "PEGAR_TOKEN_DEL_BOT"

# Los CHAT_ID corresponden a tres grupos distintos.
# Para pruebas se puede usar el mismo chat_id en los tres grupos.
# Los chat_id de grupos suelen ser números negativos.
TELEGRAM_CHAT_ID_GASTRONOMIA = "PEGAR_CHAT_ID_GRUPO_GASTRONOMIA"
TELEGRAM_CHAT_ID_TECNICA = "PEGAR_CHAT_ID_GRUPO_TECNICA"
TELEGRAM_CHAT_ID_PROMOCION = "PEGAR_CHAT_ID_GRUPO_PROMOCION"

# ==============================================================================
# INSTRUCCIONES PARA OBTENER CHAT_ID DE TELEGRAM:
# 1. Crear bot con BotFather.
# 2. Copiar el token en config.py (arriba).
# 3. Crear tres grupos en Telegram:
#    - Grupo Gastronomía
#    - Grupo Técnica
#    - Grupo Promoción
# 4. Agregar el bot a cada grupo (como administrador o miembro que pueda enviar mensajes).
# 5. Enviar un mensaje cualquiera (ej. "hola bot") en cada grupo.
# 6. Abrir en el navegador (reemplazando PEGAR_TOKEN_DEL_BOT con el token real):
#    https://api.telegram.org/botPEGAR_TOKEN_DEL_BOT/getUpdates
# 7. Buscar el campo "chat":{"id": -XXXXXXXXX} correspondiente a cada grupo en la respuesta JSON.
# 8. Copiar cada chat.id en esta configuración.
# 9. Recordar que los chat_id de grupos suelen ser números negativos (ej. -1001234567890).
# ==============================================================================
