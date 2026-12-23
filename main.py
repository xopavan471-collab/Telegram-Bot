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
# 👇 YAHAN APNA DETAIL DALO BHAI 👇
# =====================================
BOT_TOKEN = "9034120833:AAEwB88rs2O84_rR3mazZ5fItfSPZk_1eWw"
BOT_USERNAME = "@Pinterest_Savex_Bot"
OWNER_ID = 8562470788
OWNER_USERNAME = "@zexon_x"
CHANNEL_USERNAME = "@zexon_Bot_updates"
CHANNEL_LINK = "https://t.me/zexon_Bot_updates"
# =====================================

import re, json, os, requests, telebot
from telebot import types
from bs4 import BeautifulSoup
from datetime import datetime

bot = telebot.TeleBot(BOT_TOKEN)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"}
FOOTER = f"\n<blockquote>𝚃ʜᴇ 𝙿ᴏᴡᴇʀᴇᴅ : {BOT_USERNAME}</blockquote>"

# ---------- USER INFO SYSTEM ----------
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
        users[uid] = {
            "id": user.id,
            "name": user.first_name,
            "username": f"@{user.username}" if user.username else "No username",
            "first_seen": datetime.now().strftime("%d-%m-%Y %I:%M %p"),
            "count": 1
        }
    else:
        users[uid]["count"] += 1
        users[uid]["name"] = user.first_name
    with open(USERS_FILE, "w") as f: json.dump(users, f, indent=2)
    return users[uid]

# ---------- CHANNEL JOIN CHECK ----------
def is_joined(user_id):
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return True

def join_keyboard():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("ᴜᴘᴅᴀᴛᴇꜱ ☼", url=CHANNEL_LINK))
    kb.add(types.InlineKeyboardButton("ᴄʟɪᴄᴋ ᴠᴇʀɪꜰʏ ✓", callback_data="check_join"))
    kb.add(types.InlineKeyboardButton("ᴄʟᴏꜱᴇ", callback_data="close_msg"))
    return kb

# ---------- PINTEREST LOGIC ----------
def extract_url(text):
    m = re.search(r"(https?://[^\s]+)", text)
    return m.group(1) if m else None

def clean_image_url(url):
    if not url: return url
    url = re.sub(r"/236x/", "/736x/", url)
    url = re.sub(r"/474x/", "/474x/", url)
    return url

def get_media(pinterest_url):
    try:
        r = requests.get(pinterest_url, headers=HEADERS, allow_redirects=True, timeout=25)
        final_url = r.url
        soup = BeautifulSoup(r.text, "html.parser")
    except: return None, None

    video_url = None
    image_url = None

    try:
        script = soup.find("script", {"id": "__PWS_DATA__"})
        if script and script.string:
            data = json.loads(script.string)
            pins = data["props"]["initialReduxState"]["pins"]
            pin = pins[next(iter(pins))]
            videos = pin.get("videos", {}).get("video_list", {})
            for k in ["V_720P", "V_1080P", "V_480P", "V_360P", "V_EXP7", "V_EXP4"]:
                if k in videos and videos[k].get("url"):
                    video_url = videos[k]["url"]; break
            if not video_url:
                try:
                    blocks = pin.get("story_pin_data", {}).get("pages", [{}])[0].get("blocks", [{}])
                    for b in blocks:
                        v = b.get("video", {}).get("video_list", {})
                        for k in ["V_720P", "V_EXP7"]:
                            if k in v: video_url = v[k]["url"]; break
                except: pass
            image_url = pin.get("images", {}).get("orig", {}).get("url")
    except Exception as e: print("PWS fail", e)

    if video_url:
        if not image_url:
            og = soup.find("meta", property="og:image")
            image_url = og.get("content") if og else None
        return clean_image_url(image_url), video_url

    try:
        import yt_dlp
        ydl_opts = {"quiet": True, "no_warnings": True, "skip_download": True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(final_url, download=False)
            if "entries" in info and info["entries"]: info = info["entries"][0]
            if info.get("is_live") is False or info.get("formats"):
                formats = [f for f in info.get("formats", []) if f.get("vcodec") != "none"]
                if formats:
                    best = max(formats, key=lambda f: f.get("height", 0) or 0)
                    if best.get("url"): video_url = best["url"]
            if not video_url:
                image_url = info.get("thumbnail") or image_url
            else:
                image_url = info.get("thumbnail") or image_url
            if video_url or image_url:
                return clean_image_url(image_url), video_url
    except Exception as e: print("yt-dlp fail", e)

    og_v = soup.find("meta", property="og:video")
    og_i = soup.find("meta", property="og:image")
    if og_v: video_url = og_v.get("content")
    if og_i: image_url = og_i.get("content")
    return clean_image_url(image_url), video_url

temp_store = {}

# ---------- START ----------
@bot.message_handler(commands=['start', 'help'])
def start(message):
    save_user(message.from_user)
    if not is_joined(message.chat.id):
        bot.send_message(message.chat.id, f"ᴘʟᴇᴀꜱᴇ ꜰɪʀꜱᴛ ᴊᴏɪɴ ᴍʏ ᴜᴘᴅᴀᴛᴇ ᴄʜᴀɴɴᴇʟ ᴛʜᴇɴ ᴄʟɪᴄᴋ ᴠᴇʀɪꜰʏ ᴛᴏ ᴄᴏɴᴛɪɴᴜᴇ ⚠️", reply_markup=join_keyboard())
        return

    text = (
        f"<b>𝚆ᴇʟᴄᴏᴍᴇ, {message.from_user.first_name}</b>\n\n"
        f"<blockquote><b>ᴛʜᴇ ᴘɪɴᴛᴇʀᴇꜱᴛ ɪᴍᴀɢᴇ ᴅᴏᴡɴʟᴏᴀᴅᴇʀ ʙᴏᴛ ⚘</b></blockquote>\n"
        f"<blockquote>ᴡᴇ ᴄᴀɴ ᴅᴏᴡɴʟᴏᴀᴅ ᴘɪɴᴛᴇʀᴇꜱᴛ ᴘʜᴏᴛᴏ ᴀɴᴅ ᴠɪᴅᴇᴏ ɪɴꜱᴛᴀɴᴛʟʏ ᴀɴᴅ ɴᴏᴡ ʏᴏᴜ ᴄᴀɴ ᴊᴜꜱᴛ ꜱᴇɴᴅ ᴍᴇ ᴘɪɴᴛᴇʀᴇꜱᴛ ʟɪɴᴋ ᴛʜᴇɴ ᴡᴇ ꜱᴇɴᴅ ʏᴏᴜ ᴛᴡᴏ ᴏᴘᴛɪᴏɴ ᴀɴᴅ ᴡʜᴇɴ ʏᴏᴜ ꜱᴇʟᴇᴄᴛ ᴏᴘᴛɪᴏɴ ᴛʜᴇɴ ᴡᴇ ꜱᴛᴀʀᴛɪɴɢ ᴅᴏᴡɴʟᴏᴀᴅ ꜰʀᴏᴍ ʏᴏᴜʀ ᴅᴏᴡɴʟᴏᴀᴅ ꜰᴏʀᴍᴀᴛ ᴀɴᴅ ꜱᴇɴᴅ ʏᴏᴜ ᴘʜᴏᴛᴏꜱ ᴠɪᴅᴇᴏꜱ ꜰᴀꜱᴛ ꜱᴇᴄᴜʀᴇ ɪɴꜱᴛᴀɴᴛʟʏ.</blockquote>\n"
        f"<blockquote><b>ɪꜰ ʏᴏᴜ ᴡᴀɴᴛ ᴛᴏ ᴅᴏᴡɴʟᴏᴀᴅ ᴘɪɴᴛᴇʀᴇꜱᴛ ᴘʜᴏᴛᴏ ᴊᴜꜱᴛ ꜱᴇɴᴅ ᴍᴇ ᴘɪɴᴛᴇʀᴇꜱᴛ ʟɪɴᴋ ☍</b></blockquote>\n"
    )
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("ᴜᴘᴅᴀᴛᴇꜱ ☼", url=CHANNEL_LINK),
    )
    kb.add(
        types.InlineKeyboardButton("ᴅᴇᴠᴇʟᴏᴘᴇʀ ♙", url=f"https://t.me/{OWNER_USERNAME.replace('@','')}"),
        types.InlineKeyboardButton("ꜱʜᴀʀᴇ ⎆", switch_inline_query="This is pinterest Downloader Bot"),
    )
    # 👇 CLOSE BUTTON - Welcome ke neeche 👇
    kb.add(types.InlineKeyboardButton("ᴄʟᴏꜱᴇ", callback_data="close_msg"))
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=kb)

# 👇 CLOSE BUTTON KA HANDLER 👇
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

# ---------- LINK AAYA TO 2 BUTTON ----------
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

    temp_store[str(message.chat.id)] = url

    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("ᴠɪᴅᴇᴏ", callback_data="get_video"),
        types.InlineKeyboardButton("ᴘʜᴏᴛᴏ", callback_data="get_photo"),
    )
    kb.add(types.InlineKeyboardButton("ᴄʟᴏꜱᴇ", callback_data="close_msg"))
    # FIX: parse_mode HTML add kiya, tabhi blockquote dikhega
    bot.reply_to(message, "<blockquote>ᴘʟᴇᴀꜱᴇ ꜱᴇʟᴇᴄᴛ ʏᴏᴜʀ ᴅᴏᴡɴʟᴏᴀᴅ ꜰᴏʀᴍᴀᴛ ⛭</blockquote>\n", parse_mode="HTML", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data in ["get_video", "get_photo"])
def send_selected(call):
    chat_id = call.message.chat.id
    url = temp_store.get(str(chat_id))
    if not url:
        bot.answer_callback_query(call.id, "Link Expired try again", show_alert=True)
        return

    want_video = call.data == "get_video"
    # FIX: answer_callback me HTML tag nahi chalta, plain text kar diya
    bot.answer_callback_query(call.id, "Downloading...⏳")
    bot.edit_message_text("Downloading...⏳", chat_id, call.message.message_id)
    bot.send_chat_action(chat_id, "upload_video" if want_video else "upload_photo")

    image_url, video_url = get_media(url)

    try:
        if want_video:
            if video_url:
                try:
                    # FIX: parse_mode HTML add kiya, tabhi FOOTER wala blockquote sahi dikhega
                    bot.send_video(chat_id, video_url, caption=FOOTER, parse_mode="HTML")
                except:
                    data = requests.get(video_url, headers=HEADERS, timeout=60).content
                    bot.send_video(chat_id, data, caption=FOOTER, parse_mode="HTML")
            elif image_url:
                bot.send_message(chat_id, "ᴛʜɪꜱ ʟɪɴᴋ ɪꜱ ᴘʀɪᴠᴀᴛᴇ ᴀɴᴅ ɴᴏᴛ ᴀᴠᴀɪʟᴀʙʟᴇ ᴠɪᴅᴇᴏ ⚠️")
            else:
                bot.send_message(chat_id, "ꜱᴏʀʀʏ ɴᴏᴛ ᴀɴʏ ꜰᴏᴜɴᴅ 😔")
        else:
            if image_url:
                try:
                    # FIX: yahan bhi parse_mode HTML add kiya
                    bot.send_photo(chat_id, image_url, caption=FOOTER, parse_mode="HTML")
                except:
                    data = requests.get(image_url, headers=HEADERS, timeout=60).content
                    bot.send_photo(chat_id, data, caption=FOOTER, parse_mode="HTML")
            elif video_url:
                bot.send_message(chat_id, "ᴛʜɪꜱ ʟɪɴᴋ ɪꜱ ᴘʀɪᴠᴀᴛᴇ ᴀɴᴅ ɴᴏᴛ ᴀᴠᴀɪʟᴀʙʟᴇ ᴠɪᴅᴇᴏ ⚠️")
            else:
                bot.send_message(chat_id, "ꜱᴏʀʀʏ ɴᴏᴛ ᴀɴʏ ꜰᴏᴜɴᴅ 😔")
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except: pass
    except Exception as e:
        print(e)
        bot.send_message(chat_id, "ᴘʟᴇᴀꜱᴇ ᴅᴏᴡɴʟᴏᴀᴅ ᴜɴꜱᴜᴄᴄᴇꜱꜱ ᴛʀʏ ᴀɢᴀɪɴ.")

print("Final Dulhan Bot chal gaya... 👰‍♀️✨")
bot.infinity_polling()
