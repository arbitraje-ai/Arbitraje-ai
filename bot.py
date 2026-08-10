"""
Bot de Telegram - Arbitraje Financiero (Cripto + Dólar Oficial)
Basado en la arquitectura mostrada por Santiago Amat (referencia del usuario).

Fuentes de datos:
- CryptoYa API: cotizaciones USDT/USDC en exchanges argentinos (Fiwind, Lemon, Bitso, Buenbit, etc.)
- DolarAPI: cotización del dólar oficial

Requisitos:
    pip install python-telegram-bot requests --break-system-packages

Configuración:
    Completá TOKEN con el que te da @BotFather en Telegram.
"""

import os
import logging
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, JobQueue

# ============================================================
# CONFIGURACIÓN
# ============================================================
# El token se lee de la variable de entorno TELEGRAM_TOKEN (recomendado para
# hosting en la nube). Si no existe, usa el valor de acá abajo como fallback
# para pruebas locales.
TOKEN = os.environ.get("TELEGRAM_TOKEN", "TU_TELEGRAM_BOT_TOKEN")
CHAT_ID_ALERTAS = None                    # Se completa la primera vez que uses /start (ver abajo)
THRESHOLD_ALERTA = 0.7                    # % mínimo de brecha para disparar alerta automática
INTERVALO_CHEQUEO_MIN = 5                 # minutos entre chequeos automáticos

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# ============================================================
# FUNCIONES DE OBTENCIÓN DE DATOS
# ============================================================
def obtener_datos_cryptoya():
    """Trae precios de compra/venta de USDT/ARS en varios exchanges."""
    try:
        url = "https://criptoya.com/api/usdt/ars/0.1"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        logger.error(f"Error al obtener datos de CryptoYa: {e}")
        return None


def obtener_dolar_oficial():
    """Trae la cotización del dólar oficial."""
    try:
        url = "https://dolarapi.com/v1/dolares/oficial"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        logger.error(f"Error al obtener dólar oficial: {e}")
        return None


def calcular_mejor_spread(datos):
    """Devuelve el exchange más barato para comprar y el más caro para vender."""
    validos = {k: v for k, v in datos.items() if v.get("totalAsk") and v.get("totalBid")}
    if not validos:
        return None, None
    compra_min = min(validos.items(), key=lambda x: x[1]["totalAsk"])
    venta_max = max(validos.items(), key=lambda x: x[1]["totalBid"])
    return compra_min, venta_max


# ============================================================
# COMANDOS DEL BOT
# ============================================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global CHAT_ID_ALERTAS
    CHAT_ID_ALERTAS = update.effective_chat.id  # guarda el chat para alertas automáticas
    mensaje = (
        "🤖 *Bot de Arbitraje Financiero*\n\n"
        "Comandos disponibles:\n"
        "/pesos - Mejor compra/venta de USDT en ARS\n"
        "/rutas - Ruta de arbitraje directo (comprar barato, vender caro)\n"
        "/arbitraje - Triangulación Dólar Oficial → USDT → ARS\n"
        "/config - Ver umbral de alerta configurado\n"
    )
    await update.message.reply_text(mensaje, parse_mode="Markdown")


async def pesos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    datos = obtener_datos_cryptoya()
    if not datos:
        await update.message.reply_text("⚠️ Error al consultar las cotizaciones.")
        return

    compra_min, venta_max = calcular_mejor_spread(datos)
    if not compra_min:
        await update.message.reply_text("⚠️ No hay datos válidos en este momento.")
        return

    respuesta = (
        f"💵 *USDT / ARS*\n\n"
        f"🟢 *Más barato para comprar:* {compra_min[0].upper()} a ${compra_min[1]['totalAsk']:.2f}\n"
        f"🔴 *Más caro para vender:* {venta_max[0].upper()} a ${venta_max[1]['totalBid']:.2f}"
    )
    await update.message.reply_text(respuesta, parse_mode="Markdown")


async def rutas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    datos = obtener_datos_cryptoya()
    if not datos:
        await update.message.reply_text("⚠️ Error al calcular rutas.")
        return

    compra_min, venta_max = calcular_mejor_spread(datos)
    if not compra_min:
        await update.message.reply_text("⚠️ No hay datos válidos en este momento.")
        return

    precio_compra = compra_min[1]["totalAsk"]
    precio_venta = venta_max[1]["totalBid"]
    rendimiento = ((precio_venta / precio_compra) - 1) * 100

    if rendimiento > 0:
        respuesta = (
            f"🚀 *Oportunidad de Arbitraje Directo*\n"
            f"1. Comprar USDT en *{compra_min[0].upper()}* a ${precio_compra:.2f}\n"
            f"2. Vender USDT en *{venta_max[0].upper()}* a ${precio_venta:.2f}\n"
            f"📈 *Rendimiento estimado:* {rendimiento:.2f}%\n\n"
            f"_No incluye comisiones de transferencia ni retiro._"
        )
    else:
        respuesta = f"📉 No hay brechas positivas ahora mismo (mejor retorno: {rendimiento:.2f}%)."

    await update.message.reply_text(respuesta, parse_mode="Markdown")


async def arbitraje(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Triangulación: Dólar oficial -> USDT -> ARS (P2P/exchange)."""
    datos_cripto = obtener_datos_cryptoya()
    datos_oficial = obtener_dolar_oficial()

    if not datos_cripto or not datos_oficial:
        await update.message.reply_text("⚠️ Error al obtener cotizaciones para la triangulación.")
        return

    compra_min, venta_max = calcular_mejor_spread(datos_cripto)
    if not compra_min:
        await update.message.reply_text("⚠️ No hay datos válidos de cripto en este momento.")
        return

    precio_oficial_venta = datos_oficial.get("venta")  # lo que pagás para comprar USD oficial
    precio_venta_usdt_ars = venta_max[1]["totalBid"]   # lo que te dan por vender USDT en ARS

    if not precio_oficial_venta:
        await update.message.reply_text("⚠️ No se pudo obtener el precio del dólar oficial.")
        return

    # Tipo de cambio implícito de la ruta: comprar USD oficial y salir vendiendo USDT
    rendimiento = ((precio_venta_usdt_ars / precio_oficial_venta) - 1) * 100

    if rendimiento > 0:
        respuesta = (
            f"🔺 *Triangulación: Oficial → USDT → ARS*\n\n"
            f"1. Comprar USD oficial a ${precio_oficial_venta:.2f} (banco)\n"
            f"2. Transferir USD y comprar USDT/USDC\n"
            f"3. Vender USDT en *{venta_max[0].upper()}* a ${precio_venta_usdt_ars:.2f}\n\n"
            f"📈 *Rendimiento estimado:* {rendimiento:.2f}%\n"
            f"_No incluye comisiones bancarias, cupo, ni tiempos de acreditación._"
        )
    else:
        respuesta = f"📉 Triangulación no rentable ahora (retorno estimado: {rendimiento:.2f}%)."

    await update.message.reply_text(respuesta, parse_mode="Markdown")


async def config(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"⚙️ Umbral de alerta actual: {THRESHOLD_ALERTA}%\n"
        f"⏱️ Chequeo automático cada {INTERVALO_CHEQUEO_MIN} minutos."
    )


# ============================================================
# TAREA PROGRAMADA (ALERTAS AUTOMÁTICAS)
# ============================================================
async def chequeo_automatico(context: ContextTypes.DEFAULT_TYPE):
    if CHAT_ID_ALERTAS is None:
        return  # nadie inició el bot todavía, no hay a quién avisarle

    datos = obtener_datos_cryptoya()
    if not datos:
        return

    compra_min, venta_max = calcular_mejor_spread(datos)
    if not compra_min:
        return

    precio_compra = compra_min[1]["totalAsk"]
    precio_venta = venta_max[1]["totalBid"]
    rendimiento = ((precio_venta / precio_compra) - 1) * 100

    if rendimiento >= THRESHOLD_ALERTA:
        mensaje = (
            f"🚨 *¡Alerta de arbitraje!*\n\n"
            f"Comprar en *{compra_min[0].upper()}* (${precio_compra:.2f}) "
            f"y vender en *{venta_max[0].upper()}* (${precio_venta:.2f})\n"
            f"📈 Rendimiento: {rendimiento:.2f}% (umbral: {THRESHOLD_ALERTA}%)"
        )
        await context.bot.send_message(chat_id=CHAT_ID_ALERTAS, text=mensaje, parse_mode="Markdown")


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("pesos", pesos))
    app.add_handler(CommandHandler("rutas", rutas))
    app.add_handler(CommandHandler("arbitraje", arbitraje))
    app.add_handler(CommandHandler("config", config))

    # Chequeo automático cada N minutos (requiere: pip install "python-telegram-bot[job-queue]")
    app.job_queue.run_repeating(chequeo_automatico, interval=INTERVALO_CHEQUEO_MIN * 60, first=30)

    print("Bot en marcha...")
    app.run_polling()
