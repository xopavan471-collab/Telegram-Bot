import os
from flask import Flask
from threading import Thread

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is Running!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

Thread(target=run_web, daemon=True).start()

# =====================================
BOT_TOKEN = "9034120833:AAEwB88rs2O84_rR3mazZ5fItfSPZk_1eWw"
BOT_USERNAME = "@Pinterest_Savex_Bot"
OWNER_ID = 8562470788
OWNER_USERNAME = "@zexon_x"
CHANNEL_USERNAME = "@zexon_Bot_updates"
CHANNEL_LINK = "https://t.me/zexon_Bot_updates"
API_KEY = "zpi_3erswcs6c0qao0vx7phrp6b6xw"
API_URL = "https://api.zapi.ink/v1/downloader:pinterest/download"
# =====================================

import re, json, html, tempfile, requests, telebot
from telebot import types
from bs4 import BeautifulSoup
from datetime import datetime

bot = telebot.TeleBot(BOT_TOKEN)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"}
FOOTER = f"\n<blockquote>𝚃ʜᴇ 𝙿ᴏᴡᴇʀᴇᴅ : {BOT_USERNAME}</blockquote>"

# ---------- COLOR BUTTON (purani library me bhi chalega) ----------
def cbtn(text, style="primary", **kwargs):
    try:
        return types.InlineKeyboardButton(text, style=style, **kwargs)
    except TypeError:
        b = types.InlineKeyboardButton(text, **kwargs)
        b.style = style
        return b

# ---------- USER INFO ----------
USERS_FILE = "users.json"
def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r") as f: return json.load(f)
        except: return {}
    return {}

def save_user(user):
    users = load_users()
    uid = str(user.id)
    if uid not in users:
        users[uid] = {"id": user.id, "name": user.first_name,
            "username": f"@{user.username}" if user.username else "No username",
            "first_seen": datetime.now().strftime("%d-%m-%Y %I:%M %p"), "count": 1}
    else:
        users[uid]["count"] += 1
        users[uid]["name"] = user.first_name
    with open(USERS_FILE, "w") as f: json.dump(users, f, indent=2)
    return users[uid]

def is_joined(user_id):
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return True

def join_keyboard():
    kb = types.InlineKeyboardMarkup()
    kb.add(cbtn("ᴜᴘᴅᴀᴛᴇꜱ ☼", "primary", url=CHANNEL_LINK))
    kb.add(cbtn("ᴄʟɪᴄᴋ ᴠᴇʀɪꜰʏ ✓", "success", callback_data="check_join"))
    kb.add(cbtn("ᴄʟᴏꜱᴇ", "danger", callback_data="close_msg"))
    return kb

def extract_url(text):
    m = re.search(r"(https?://[^\s]+)", text)
    return m.group(1) if m else None

def clean_image_url(url):
    if not url: return url
    return re.sub(r"/236x/", "/736x/", url)

def saaf(url):
    return url.replace("\\u002F", "/").replace("\\/", "/").replace("&amp;", "&").strip('",')

def urls_se_media(text):
    text = saaf(text)
    urls = [saaf(u) for u in re.findall(r"https?://[^\s\"'<>]+", text)]
    video_url = next((u for u in urls if ".mp4" in u), None) or next((u for u in urls if ".m3u8" in u), None)
    image_url = next((u for u in urls if any(x in u for x in [".jpg", ".jpeg", ".png", ".webp"])), None)
    return clean_image_url(image_url), video_url

# ---------- API SE (GET, phir POST) ----------
def get_media_from_api(pinterest_url):
    if not API_KEY:
        return None, None
    headers = {**HEADERS, "Authorization": f"Bearer {API_KEY}",
               "x-api-key": API_KEY, "X-API-Key": API_KEY}
    tries = [
        ("GET", {"params": {"url": pinterest_url}}),
        ("POST", {"json": {"url": pinterest_url}}),
        ("POST", {"data": {"url": pinterest_url}}),
    ]
    for method, kwargs in tries:
        try:
            r = requests.request(method, API_URL, headers=headers, timeout=30, **kwargs)
            print(f"API {method} status:", r.status_code, r.text[:300])
            if r.status_code == 200:
                image_url, video_url = urls_se_media(r.text)
                print("API se mila:", image_url, video_url)
                if image_url or video_url:
                    return image_url, video_url
        except Exception as e:
            print(f"API {method} fail", e)
    return None, None

# ---------- CODE SE ----------
def get_media_from_code(pinterest_url):
    image_url = None
    video_url = None
    final_url = pinterest_url
    try:
        r = requests.get(pinterest_url, headers=HEADERS, allow_redirects=True, timeout=25)
        final_url = r.url
        print("Pinterest page status:", r.status_code, final_url)
        page = saaf(r.text)
        soup = BeautifulSoup(page, "html.parser")
        mp4s = re.findall(r"https://[^\s\"'<>]+\.mp4[^\s\"'<>]*", page)
        m3u8s = re.findall(r"https://[^\s\"'<>]+\.m3u8[^\s\"'<>]*", page)
        if mp4s:
            video_url = next((u for u in mp4s if "720" in u), mp4s[0])
        elif m3u8s:
            video_url = m3u8s[0]
        og_i = soup.find("meta", property="og:image")
        if og_i:
            image_url = og_i.get("content")
        if not image_url:
            imgs = re.findall(r"https://i\.pinimg\.com/[^\s\"'<>]+\.(?:jpg|png|webp)", page)
            if imgs:
                image_url = imgs[0]
    except Exception as e:
        print("Page fail", e)

    # Page se video na mile to yt-dlp se pata karo video hai ya nahi
    if not video_url:
        try:
            import yt_dlp
            with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True, "http_headers": HEADERS}) as ydl:
                info = ydl.extract_info(final_url, download=False)
                if "entries" in info and info["entries"]:
                    info = info["entries"][0]
                formats = [f for f in info.get("formats", []) if f.get("vcodec") != "none" and f.get("url")]
                if formats:
                    video_url = max(formats, key=lambda f: f.get("height", 0) or 0)["url"]
                image_url = image_url or info.get("thumbnail")
        except Exception as e:
            print("yt-dlp check fail:", e)

    print("Code se mila:", image_url, video_url)
    return clean_image_url(image_url), video_url

def get_media(pinterest_url, want_video=True):
    image_url, video_url = get_media_from_api(pinterest_url)
    if want_video and video_url:
        return image_url, video_url
    if not want_video and image_url:
        return image_url, video_url
    print("API se nahi mila, code se try...")
    img2, vid2 = get_media_from_code(pinterest_url)
    return (img2 or image_url), (vid2 or video_url)

# ---------- VIDEO DOWNLOAD ----------
def download_video(video_url, pinterest_url):
    for target in [video_url, pinterest_url]:
        if not target:
            continue
        try:
            import yt_dlp
            tmp = tempfile.mkdtemp()
            opts = {
                "quiet": True, "no_warnings": True,
                "outtmpl": os.path.join(tmp, "video.%(ext)s"),
                "format": "best[ext=mp4]/best",
                "merge_output_format": "mp4",
                "http_headers": HEADERS,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.extract_info(target, download=True)
            for f in os.listdir(tmp):
                path = os.path.join(tmp, f)
                if os.path.getsize(path) > 50000:
                    print("yt-dlp se download hua:", path, os.path.getsize(path))
                    return path
        except Exception as e:
            print("yt-dlp download fail:", e)

    if video_url and ".mp4" in video_url:
        try:
            headers = {**HEADERS, "Referer": "https://www.pinterest.com/"}
            r = requests.get(video_url, headers=headers, timeout=90)
            print("MP4 size:", len(r.content), r.headers.get("content-type"))
            if len(r.content) > 50000 and b"ftyp" in r.content[:32]:
                path = os.path.join(tempfile.mkdtemp(), "video.mp4")
                with open(path, "wb") as f:
                    f.write(r.content)
                return path
        except Exception as e:
            print("MP4 download fail:", e)
    return None

temp_store = {}

@bot.message_handler(commands=['start', 'help'])
def start(message):
    save_user(message.from_user)
    if not is_joined(message.chat.id):
        bot.send_message(message.chat.id, "ᴘʟᴇᴀꜱᴇ ꜰɪʀꜱᴛ ᴊᴏɪɴ ᴍʏ ᴜᴘᴅᴀᴛᴇ ᴄʜᴀɴɴᴇʟ ᴛʜᴇɴ ᴄʟɪᴄᴋ ᴠᴇʀɪꜰʏ ᴛᴏ ᴄᴏɴᴛɪɴᴜᴇ ⚠️", reply_markup=join_keyboard())
        return
    text = (
        f"<b>𝚆ᴇʟᴄᴏᴍᴇ, {html.escape(message.from_user.first_name or '')}</b>\n\n"
        f"<blockquote><b>ᴛʜᴇ ᴘɪɴᴛᴇʀᴇꜱᴛ ɪᴍᴀɢᴇ ᴅᴏᴡɴʟᴏᴀᴅᴇʀ ʙᴏᴛ ⚘</b></blockquote>\n"
        f"<blockquote>ᴡᴇ ᴄᴀɴ ᴅᴏᴡɴʟᴏᴀᴅ ᴘɪɴᴛᴇʀᴇꜱᴛ ᴘʜᴏᴛᴏ ᴀɴᴅ ᴠɪᴅᴇᴏ ɪɴꜱᴛᴀɴᴛʟʏ ᴀɴᴅ ɴᴏᴡ ʏᴏᴜ ᴄᴀɴ ᴊᴜꜱᴛ ꜱᴇɴᴅ ᴍᴇ ᴘɪɴᴛᴇʀᴇꜱᴛ ʟɪɴᴋ ᴛʜᴇɴ ᴡᴇ ꜱᴇɴᴅ ʏᴏᴜ ᴛᴡᴏ ᴏᴘᴛɪᴏɴ ᴀɴᴅ ᴡʜᴇɴ ʏᴏᴜ ꜱᴇʟᴇᴄᴛ ᴏᴘᴛɪᴏɴ ᴛʜᴇɴ ᴡᴇ ꜱᴛᴀʀᴛɪɴɢ ᴅᴏᴡɴʟᴏᴀᴅ ꜰʀᴏᴍ ʏᴏᴜʀ ᴅᴏᴡɴʟᴏᴀᴅ ꜰᴏʀᴍᴀᴛ ᴀɴᴅ ꜱᴇɴᴅ ʏᴏᴜ ᴘʜᴏᴛᴏꜱ ᴠɪᴅᴇᴏꜱ ꜰᴀꜱᴛ ꜱᴇᴄᴜʀᴇ ɪɴꜱᴛᴀɴᴛʟʏ.</blockquote>\n"
        f"<blockquote><b>ɪꜰ ʏᴏᴜ ᴡᴀɴᴛ ᴛᴏ ᴅᴏᴡɴʟᴏᴀᴅ ᴘɪɴᴛᴇʀᴇꜱᴛ ᴘʜᴏᴛᴏ ᴊᴜꜱᴛ ꜱᴇɴᴅ ᴍᴇ ᴘɪɴᴛᴇʀᴇꜱᴛ ʟɪɴᴋ ☍</b></blockquote>\n"
    )
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(cbtn("ᴜᴘᴅᴀᴛᴇꜱ ☼", "success", url=CHANNEL_LINK))
    kb.add(
        cbtn("ᴅᴇᴠᴇʟᴏᴘᴇʀ ♙", "primary", url=f"https://t.me/{OWNER_USERNAME.replace('@','')}"),
        cbtn("ꜱʜᴀʀᴇ ⎆", "primary", switch_inline_query="This is pinterest Downloader Bot"),
    )
    kb.add(cbtn("ᴄʟᴏꜱᴇ", "danger", callback_data="close_msg"))
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data == "close_msg")
def close_msg(call):
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        bot.answer_callback_query(call.id, "Already closed")
        return
    bot.answer_callback_query(call.id, "𝗖𝗹𝗼𝘀𝗲𝗱 ✅")

@bot.callback_query_handler(func=lambda c: c.data == "check_join")
def check_join(call):
    if is_joined(call.from_user.id):
        bot.answer_callback_query(call.id, "ᴛʜᴀɴᴋ ʏᴏᴜ ꜱᴏ ᴍᴜᴄʜ ᴀɴᴅ ɴᴏᴡ ʏᴏᴜ ᴄᴀɴ ᴄᴏɴᴛɪɴᴜᴇ ☻")
        bot.delete_message(call.message.chat.id, call.message.message_id)
        start(call.message)
    else:
        bot.answer_callback_query(call.id, "ᴅᴇᴀʀ ᴘᴀʜʟᴇ ᴄʜᴀɴɴᴇʟ ᴊᴏɪɴ ᴋᴀʀɴᴇ ᴋᴀ ᴋᴀꜱᴛ ᴋᴀʀᴇ ❌", show_alert=True)

@bot.message_handler(commands=['users', 'stats'])
def users_cmd(message):
    if message.from_user.id != OWNER_ID:
        bot.reply_to(message, "ᴛʜɪꜱ ᴄᴏᴍᴍᴀɴᴅ ᴏɴʟʏ ꜰᴏʀ ᴏᴡɴᴇʀ 😎")
        return
    users = load_users()
    text = f"👥 **Total Users: {len(users)}**\n\n"
    for u in list(users.values())[-20:]:
        text += f"• {u['name']} ({u['username']}) - ID: `{u['id']}`\n  Aaya: {u['first_seen']} | Use: {u['count']} baar\n"
    bot.reply_to(message, text, parse_mode="Markdown")

# ---------- LINK AAYA ----------
@bot.message_handler(func=lambda m: True)
def handle(message):
    save_user(message.from_user)
    if not is_joined(message.chat.id):
        bot.reply_to(message, "ᴅᴇᴀʀ ᴘᴀʜʟᴇ ᴄʜᴀɴɴᴇʟ ᴊᴏɪɴ ᴋᴀʀɴᴇ ᴋᴀ ᴋᴀꜱᴛ ᴋᴀʀᴇ ⚠️", reply_markup=join_keyboard())
        return
    url = extract_url(message.text or "")
    if not url or ("pinterest" not in url and "pin.it" not in url):
        bot.reply_to(message, "ᴛʜɪꜱ ɪꜱ ɴᴏᴛ ᴘɪɴᴛᴇʀᴇꜱᴛ ʟɪɴᴋ ᴏᴋ ❌")
        return

    wait = bot.reply_to(message, "Checking...⏳")
    image_url, video_url = get_media(url, want_video=True)
    print("Handle me mila:", image_url, video_url)

    # VIDEO hai to 2 button, default color
    if video_url:
        temp_store[str(message.chat.id)] = {"url": url, "image": image_url, "video": video_url}
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(
            types.InlineKeyboardButton("ᴠɪᴅᴇᴏ", callback_data="get_video"),
            types.InlineKeyboardButton("ᴘʜᴏᴛᴏ", callback_data="get_photo"),
        )
        kb.add(types.InlineKeyboardButton("ᴄʟᴏꜱᴇ", callback_data="close_msg"))
        bot.edit_message_text("<blockquote>ᴘʟᴇᴀꜱᴇ ꜱᴇʟᴇᴄᴛ ʏᴏᴜʀ ᴅᴏᴡɴʟᴏᴀᴅ ꜰᴏʀᴍᴀᴛ ⛭</blockquote>",
            message.chat.id, wait.message_id, parse_mode="HTML", reply_markup=kb)
        return

    # Sirf PHOTO hai to seedha photo, button nahi
    if image_url:
        try:
            data = requests.get(image_url, headers={**HEADERS, "Referer": "https://www.pinterest.com/"}, timeout=60).content
            bot.send_photo(message.chat.id, data, caption=FOOTER, parse_mode="HTML")
            bot.delete_message(message.chat.id, wait.message_id)
        except Exception as e:
            print("Photo fail:", e)
            bot.edit_message_text("ᴘʟᴇᴀꜱᴇ ᴅᴏᴡɴʟᴏᴀᴅ ᴜɴꜱᴜᴄᴄᴇꜱꜱ ᴛʀʏ ᴀɢᴀɪɴ.", message.chat.id, wait.message_id)
        return

    # Kuch nahi mila to yt-dlp se seedha video kheench lo
    path = download_video(None, url)
    if path:
        with open(path, "rb") as f:
            bot.send_video(message.chat.id, f, caption=FOOTER, parse_mode="HTML", supports_streaming=True)
        try: os.remove(path)
        except: pass
        bot.delete_message(message.chat.id, wait.message_id)
        return

    bot.edit_message_text("ꜱᴏʀʀʏ ɴᴏᴛ ᴀɴʏ ꜰᴏᴜɴᴅ 😔", message.chat.id, wait.message_id)

@bot.callback_query_handler(func=lambda c: c.data in ["get_video", "get_photo"])
def send_selected(call):
    chat_id = call.message.chat.id
    saved = temp_store.get(str(chat_id))
    if not saved:
        bot.answer_callback_query(call.id, "Link Expired try again", show_alert=True)
        return
    url = saved["url"]
    image_url, video_url = saved["image"], saved["video"]
    want_video = call.data == "get_video"
    bot.answer_callback_query(call.id, "Downloading...⏳")
    try:
        bot.edit_message_text("Downloading...⏳", chat_id, call.message.message_id)
    except: pass
    bot.send_chat_action(chat_id, "upload_video" if want_video else "upload_photo")

    try:
        if want_video:
            path = download_video(video_url, url)
            if path:
                with open(path, "rb") as f:
                    bot.send_video(chat_id, f, caption=FOOTER, parse_mode="HTML", supports_streaming=True)
                try: os.remove(path)
                except: pass
            elif image_url:
                bot.send_message(chat_id, "ᴛʜɪꜱ ʟɪɴᴋ ɪꜱ ᴘʀɪᴠᴀᴛᴇ ᴀɴᴅ ɴᴏᴛ ᴀᴠᴀɪʟᴀʙʟᴇ ᴠɪᴅᴇᴏ ⚠️")
            else:
                bot.send_message(chat_id, "ꜱᴏʀʀʏ ɴᴏᴛ ᴀɴʏ ꜰᴏᴜɴᴅ 😔")
        else:
            if image_url:
                data = requests.get(image_url, headers={**HEADERS, "Referer": "https://www.pinterest.com/"}, timeout=60).content
                bot.send_photo(chat_id, data, caption=FOOTER, parse_mode="HTML")
            elif video_url:
                bot.send_message(chat_id, "ᴛʜɪꜱ ʟɪɴᴋ ɪꜱ ᴘʀɪᴠᴀᴛᴇ ᴀɴᴅ ɴᴏᴛ ᴀᴠᴀɪʟᴀʙʟᴇ ᴠɪᴅᴇᴏ ⚠️")
            else:
                bot.send_message(chat_id, "ꜱᴏʀʀʏ ɴᴏᴛ ᴀɴʏ ꜰᴏᴜɴᴅ 😔")
        try: bot.delete_message(chat_id, call.message.message_id)
        except: pass
    except Exception as e:
        print("Bhejne me fail:", e)
        bot.send_message(chat_id, "ᴘʟᴇᴀꜱᴇ ᴅᴏᴡɴʟᴏᴀᴅ ᴜɴꜱᴜᴄᴄᴇꜱꜱ ᴛʀʏ ᴀɢᴀɪɴ.")

print("Final Dulhan Bot chal gaya... 👰‍♀️✨")
bot.infinity_polling()
