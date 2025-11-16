from flask import Flask
import threading
import telebot

app = Flask(__name__)

@app.route("/", methods=["GET"])
def home():
    return "salom bot ishlayapti", 200

# ======================================
# BOT
TOKEN = "7359713313:AAGbK1Bj_k1dRt259fRkUM0fn4g_Gau79_8"

bot = telebot.TeleBot(TOKEN)
# ======================================
# Botni kodlari

import telebot
import instaloader
import os
import time
import shutil
from io import BytesIO
import logging
import re

# Logging sozlamalari
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot tokeni (BotFather'dan olingan)
BOT_TOKEN = "7359713313:AAGbK1Bj_k1dRt259fRkUM0fn4g_Gau79_8"

bot = telebot.TeleBot(BOT_TOKEN)

# Instaloader sozlamalari
loader = instaloader.Instaloader(
    download_comments=False,
    download_geotags=False,
    download_pictures=False,
    download_video_thumbnails=False,
    save_metadata=False,
    compress_json=False,
    download_videos=True,
    filename_pattern='{shortcode}'
)

# Yuklangan videolar saqlanadigan papka
DOWNLOAD_DIR = "downloads"
if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)

video_file = None
folder_name = None

@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id, "Salom! Instagram video havolasini yuboring (masalan, https://www.instagram.com/reel/ABC123/). Video avval bazaga saqlanadi va keyin yuboriladi.")

def extract_shortcode(url):
    """URL'dan shortcode'ni ajratish"""
    patterns = [
        r'/p/([A-Za-z0-9_-]+)',
        r'/reel/([A-Za-z0-9_-]+)',
        r'/tv/([A-Za-z0-9_-]+)'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

@bot.message_handler(func=lambda message: True)
def get_instagram_video(message):
    global video_file, folder_name
    url = message.text.strip()

    # Shortcode'ni ajratish
    shortcode = extract_shortcode(url)
    if not shortcode:
        bot.reply_to(message, "Noto'g'ri link. Instagram video havolasini tekshirib yuboring.")
        return

    folder_name = shortcode
    loader_message = bot.send_message(message.chat.id, "Video yuklanmoqda...")

    start_time = time.time()
    try:
        # Postni olish
        post = instaloader.Post.from_shortcode(loader.context, shortcode)
        if not post.is_video:
            bot.delete_message(message.chat.id, loader_message.message_id)
            bot.reply_to(message, "Bu havolada video topilmadi.")
            return

        # Postni temp papkaga yuklash
        loader.download_post(post, target=shortcode)
        video_file = f"{shortcode}/{shortcode}.mp4"
        if not os.path.exists(video_file):
            bot.delete_message(message.chat.id, loader_message.message_id)
            bot.reply_to(message, "Video fayl topilmadi.")
            return

        # Videoni DOWNLOAD_DIR ga ko'chirish
        saved_video_path = os.path.join(DOWNLOAD_DIR, f"{shortcode}_{post.owner_username}.mp4")
        shutil.move(video_file, saved_video_path)

        download_time = time.time() - start_time
        logger.info(f"Yuklash vaqti: {download_time:.2f} soniya")

        # Videoni BytesIO orqali yuborish
        send_start_time = time.time()
        with open(saved_video_path, "rb") as f:
            video_bytes = BytesIO(f.read())
            video_bytes.seek(0)
            bot.send_video(message.chat.id, video_bytes, timeout=60)

        send_time = time.time() - send_start_time
        logger.info(f"Yuborish vaqti: {send_time:.2f} soniya")

        bot.delete_message(message.chat.id, loader_message.message_id)

    except instaloader.exceptions.TooManyRequestsException:
        bot.delete_message(message.chat.id, loader_message.message_id)
        bot.reply_to(message, "Instagram cheklovlari. 10 soniyadan so'ng qayta urinib ko'ring.")
    except instaloader.exceptions.LoginRequiredException:
        bot.delete_message(message.chat.id, loader_message.message_id)
        bot.reply_to(message, "Bu post uchun login kerak. Public post ekanligini tekshiring.")
    except instaloader.exceptions.ConnectionException as e:
        bot.delete_message(message.chat.id, loader_message.message_id)
        bot.reply_to(message, f"Instagram xatosi (masalan, 403): {str(e)}. VPN ishlatib ko'ring.")
    except Exception as e:
        bot.delete_message(message.chat.id, loader_message.message_id)
        bot.reply_to(message, f"Xatolik: {str(e)}")
    finally:
        # Temp papkani tozalash
        if folder_name and os.path.exists(folder_name):
            shutil.rmtree(folder_name, ignore_errors=True)
            video_file = None
            folder_name = None

bot.infinity_polling()

@bot.message_handler(commands=["start"])
def start(msg):
    bot.reply_to(msg, "Salom, bot ishlavotd!")

# ======================================
#  Botni va Serverni ishga tushrsh

def run_bot():
    bot.polling(non_stop=True)

if __name__ == "__main__":
    threading.Thread(target=run_bot).start()
    app.run(host="0.0.0.0", port=5000, debug=True)
