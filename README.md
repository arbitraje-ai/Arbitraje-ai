# Bot de Arbitraje Financiero (Telegram)

Bot que consulta cotizaciones de USDT/ARS en varios exchanges argentinos (vía CryptoYa)
y el dólar oficial (vía DolarAPI), calcula brechas de arbitraje directo y triangulado,
y manda alertas automáticas cuando el rendimiento supera un umbral configurable.

## 1. Crear el bot en Telegram

1. Hablá con **@BotFather** en Telegram.
2. Enviá `/newbot`, elegí nombre y username.
3. Copiá el token que te da (ej: `123456789:ABCdefGhIJKlmNoPQRstuVwxYZ`).

## 2. Instalar dependencias

```bash
pip install -r requirements.txt --break-system-packages
```

## 3. Configurar

Abrí `bot.py` y completá:

```python
TOKEN = "TU_TELEGRAM_BOT_TOKEN"
THRESHOLD_ALERTA = 0.7   # % mínimo de brecha para alertar
INTERVALO_CHEQUEO_MIN = 5
```

## 4. Correr el bot

```bash
python bot.py
```

Andá a Telegram, buscá tu bot por su username, y enviale `/start`.
A partir de ahí el bot va a guardar tu chat_id en memoria y te va a mandar
alertas automáticas cada vez que detecte una brecha mayor al umbral configurado.

## Comandos

| Comando | Qué hace |
|---|---|
| `/start` | Inicia el bot y registra tu chat para alertas |
| `/pesos` | Muestra el exchange más barato para comprar y más caro para vender USDT/ARS |
| `/rutas` | Calcula el rendimiento de arbitraje directo (comprar barato, vender caro) |
| `/arbitraje` | Triangulación: Dólar oficial → USDT → ARS |
| `/config` | Muestra el umbral de alerta configurado |

## Notas importantes

- **Comisiones no incluidas**: los cálculos de rendimiento NO restan comisiones de
  transferencia, retiro de exchange, ni el spread de compra/venta del banco para el
  dólar oficial. El % mostrado es bruto — restale entre 0.5% y 2% según tu circuito
  real antes de operar.
- **Persistencia del chat_id**: en este script básico, `CHAT_ID_ALERTAS` vive en memoria
  y se resetea si reiniciás el bot (tenés que mandar `/start` de nuevo). Para uso serio
  24/7, conviene guardarlo en un archivo o base de datos (ej. SQLite) para que sobreviva
  a reinicios.
- **Hosting 24/7**: para que el bot corra todo el tiempo sin tu compu prendida, subilo a
  un VPS (DigitalOcean, Hetzner) o un servicio como Render/Railway/Fly.io.
- **APIs usadas son públicas y gratuitas**: CryptoYa (`criptoya.com/api`) y DolarAPI
  (`dolarapi.com`). Si alguna cambia su formato de respuesta, revisá su documentación
  oficial para ajustar las claves (`totalAsk`, `totalBid`, `venta`, etc.).
