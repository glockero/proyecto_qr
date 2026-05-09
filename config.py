# Configuracion de Telegram para el sistema de asistencia.
#
# 1. Cree el bot desde Telegram hablando con BotFather.
# 2. Pegue el token del bot en TELEGRAM_BOT_TOKEN.
# 3. Cree tres grupos distintos: Gastronomia, Tecnica y Promocion.
# 4. Agregue el bot a cada grupo y obtenga el chat_id de cada uno.
# 5. Para pruebas puede usar el mismo chat_id en los tres grupos.
# 6. Los chat_id de grupos suelen ser numeros negativos.
# 7. Si TELEGRAM_ENABLED = False, el sistema guarda solicitudes sin intentar enviar Telegram.

TELEGRAM_BOT_TOKEN = "PEGAR_TOKEN_DEL_BOT"

TELEGRAM_CHAT_ID_GASTRONOMIA = "PEGAR_CHAT_ID_GRUPO_GASTRONOMIA"
TELEGRAM_CHAT_ID_TECNICA = "PEGAR_CHAT_ID_GRUPO_TECNICA"
TELEGRAM_CHAT_ID_PROMOCION = "PEGAR_CHAT_ID_GRUPO_PROMOCION"

TELEGRAM_ENABLED = True
