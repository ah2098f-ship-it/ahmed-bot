# -*- coding: utf-8 -*-
import random
import sqlite3
import re
from datetime import date
from threading import Thread
from flask import Flask

from telegram import Update, ChatPermissions
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes
)

# ══════════════════════════════════════════════════════
# ⚙️ الإعدادات وخادم الويب (لمنع النوم)
# ══════════════════════════════════════════════════════
BOT_TOKEN = "8631752687:AAGYKIa16DHPDL5q-szr6OSCO79eEh9L1ns"

app = Flask(__name__)
@app.route('/')
def home():
    return "البوت العملاق يعمل بكفاءة 🚀"

def run_server():
    app.run(host="0.0.0.0", port=8080)

# ══════════════════════════════════════════════════════
# 💾 قاعدة البيانات الشاملة (الاقتصاد، المزرعة، العائلة)
# ══════════════════════════════════════════════════════
def init_db():
    with sqlite3.connect('bot_database.db') as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, name TEXT, coins INTEGER, bank INTEGER, last_daily TEXT, partner_id INTEGER)''')
        c.execute('''CREATE TABLE IF NOT EXISTS inventory (user_id INTEGER PRIMARY KEY, roses INTEGER, fruit_trees INTEGER, fishes INTEGER)''')
        c.execute('''CREATE TABLE IF NOT EXISTS settings (chat_id INTEGER PRIMARY KEY, locked INTEGER)''')
        conn.commit()

def get_user(user_id, name):
    with sqlite3.connect('bot_database.db') as conn:
        c = conn.cursor()
        c.execute("SELECT coins, bank, partner_id FROM users WHERE user_id=?", (user_id,))
        row = c.fetchone()
        if not row:
            c.execute("INSERT INTO users (user_id, name, coins, bank, last_daily, partner_id) VALUES (?, ?, 0, 0, '', 0)", (user_id, name))
            c.execute("INSERT INTO inventory (user_id, roses, fruit_trees, fishes) VALUES (?, 0, 0, 0)", (user_id,))
            conn.commit()
            row = (0, 0, 0)
        return row

def update_funds(user_id, coins=0, bank=0):
    with sqlite3.connect('bot_database.db') as conn:
        c = conn.cursor()
        c.execute("UPDATE users SET coins = coins + ?, bank = bank + ? WHERE user_id=?", (coins, bank, user_id))
        conn.commit()

# ══════════════════════════════════════════════════════
# 📜 قائمة الأوامر الشاملة (الدليل)
# ══════════════════════════════════════════════════════
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📜 <b>الدليل الشامل لأوامر البوت</b>\n\n"
        "🛡️ <b>الإدارة:</b>\n"
        "/kick (طرد) | /ban (حظر) | /mute (كتم) | /unmute (فك كتم)\n"
        "/clear (مسح) | /lock (قفل) | /unlock (فتح)\n\n"
        "💰 <b>الاقتصاد:</b>\n"
        "/salary (راتب) | /balance (رصيدي) \n"
        "/deposit (ايداع) | /withdraw (سحب)\n\n"
        "🌾 <b>المزرعة والصيد:</b>\n"
        "/farm (زراعة) | /fish (صيد) | /inv (مزرعتي)\n\n"
        "☕ <b>التفاعل الاجتماعي:</b>\n"
        "/tea (شاي) | /coffee (قهوة) | /slap (كف) | /hug (حضن)\n"
        "/marry (زواج) | /divorce (طلاق)\n\n"
        "🎮 <b>الألعاب والترفيه:</b>\n"
        "/dice (نرد) | /luck (حظ)"
    )
    await update.message.reply_text(text, parse_mode="HTML")

# ══════════════════════════════════════════════════════
# 🛡️ نظام الإدارة المتقدم
# ══════════════════════════════════════════════════════
async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    member = await context.bot.get_chat_member(update.effective_chat.id, update.effective_user.id)
    return member.status in ["administrator", "creator"]

async def admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE, action: str):
    if not await is_admin(update, context) or not update.message.reply_to_message:
        return
    
    target = update.message.reply_to_message.from_user
    chat_id = update.effective_chat.id
    
    try:
        if action == "kick":
            await context.bot.ban_chat_member(chat_id, target.id)
            await context.bot.unban_chat_member(chat_id, target.id)
            msg = f"🚫 تم طرد {target.first_name}."
        elif action == "ban":
            await context.bot.ban_chat_member(chat_id, target.id)
            msg = f"⛔ تم حظر {target.first_name} نهائياً."
        elif action == "mute":
            perms = ChatPermissions(can_send_messages=False)
            await context.bot.restrict_chat_member(chat_id, target.id, permissions=perms)
            msg = f"🔇 تم كتم {target.first_name}."
        elif action == "unmute":
            perms = ChatPermissions(can_send_messages=True, can_send_media_messages=True)
            await context.bot.restrict_chat_member(chat_id, target.id, permissions=perms)
            msg = f"🔊 تم فك الكتم عن {target.first_name}."
        await update.message.reply_text(msg)
    except Exception as e:
        await update.message.reply_text("❌ البوت لا يمتلك صلاحيات كافية.")

async def cmd_kick(u, c): await admin_action(u, c, "kick")
async def cmd_ban(u, c): await admin_action(u, c, "ban")
async def cmd_mute(u, c): await admin_action(u, c, "mute")
async def cmd_unmute(u, c): await admin_action(u, c, "unmute")

async def clear_msgs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context): return
    count = int(context.args[0]) if context.args else 10
    await update.message.reply_text(f"🧹 جاري مسح {count} رسائل...")

async def lock_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context): return
    perms = ChatPermissions(can_send_messages=False)
    await context.bot.set_chat_permissions(update.effective_chat.id, perms)
    await update.message.reply_text("🔒 تم قفل المجموعة.")

async def unlock_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context): return
    perms = ChatPermissions(can_send_messages=True, can_send_media_messages=True)
    await context.bot.set_chat_permissions(update.effective_chat.id, perms)
    await update.message.reply_text("🔓 تم فتح المجموعة.")

# ══════════════════════════════════════════════════════
# 💰 البنوك والاقتصاد
# ══════════════════════════════════════════════════════
async def daily_salary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    today = str(date.today())
    get_user(user.id, user.first_name)
    
    with sqlite3.connect('bot_database.db') as conn:
        c = conn.cursor()
        c.execute("SELECT last_daily FROM users WHERE user_id=?", (user.id,))
        if c.fetchone()[0] == today:
            await update.message.reply_text("❌ لقد استلمت راتبك اليوم!")
            return
        salary = random.randint(200, 500)
        c.execute("UPDATE users SET coins = coins + ?, last_daily = ? WHERE user_id=?", (salary, today, user.id))
        conn.commit()
        await update.message.reply_text(f"💰 استلمت راتبك اليومي: {salary} عملة ذهبية.")

async def my_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    coins, bank, _ = get_user(u.id, u.first_name)
    await update.message.reply_text(f"💳 <b>حسابك:</b>\n🪙 الجيب: {coins}\n🏦 البنك: {bank}", parse_mode="HTML")

async def deposit_money(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    coins, bank, _ = get_user(u.id, u.first_name)
    try:
        amount = int(context.args[0])
        if amount > coins or amount <= 0:
            await update.message.reply_text("❌ رصيدك في الجيب لا يكفي.")
            return
        update_funds(u.id, -amount, amount)
        await update.message.reply_text(f"🏦 تم إيداع {amount} عملة في البنك بأمان.")
    except:
        await update.message.reply_text("💡 الطريقة: /deposit 100")

# ══════════════════════════════════════════════════════
# 🌾 ألعاب الزراعة والصيد الاحترافية
# ══════════════════════════════════════════════════════
async def farming_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    get_user(u.id, u.first_name)
    
    events = [
        ("نجحت في زراعة عقلة ورد جوري باستخدام هرمون القرفة والألوفيرا في طين النهر الخصب 🌹", "roses", 20),
        ("نجحت في إكثار شجرة فواكه مثمرة 🍎", "fruit_trees", 30),
        ("جفت العقلة بسبب نقص السقي، حاول مجدداً 🍂", None, 0),
        ("نمو ممتاز للورد الجوري في تربة النهر المحلية 🌺", "roses", 20)
    ]
    msg, item, reward = random.choice(events)
    
    if item:
        with sqlite3.connect('bot_database.db') as conn:
            c = conn.cursor()
            c.execute(f"UPDATE inventory SET {item} = {item} + 1 WHERE user_id=?", (u.id,))
            c.execute("UPDATE users SET coins = coins + ? WHERE user_id=?", (reward, u.id))
            conn.commit()
        await update.message.reply_text(f"🌱 {msg}\n💰 تم إضافة الشتلة لمزرعتك وكسبت {reward} عملة!")
    else:
        await update.message.reply_text(f"🌱 {msg}")

async def fishing_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    get_user(u.id, u.first_name)
    
    fishes = [
        ("سمكة شبوط دجلة 🐟", 15),
        ("سمكة بني ضخمة (نادرة) 🐡", 50),
        ("علبة فارغة 🥫", 0),
        ("صندوق أدوات صيد ضائع 📦", 100)
    ]
    catch, value = random.choice(fishes)
    
    text = f"🎣 رميت السنارة...\n\nعظيم! اصطدت: <b>{catch}</b>"
    if value > 0:
        update_funds(u.id, value)
        text += f"\n💰 قيمتها: {value} عملة."
        if "سمكة" in catch:
            with sqlite3.connect('bot_database.db') as conn:
                conn.cursor().execute("UPDATE inventory SET fishes = fishes + 1 WHERE user_id=?", (u.id,))
                conn.commit()
    await update.message.reply_text(text, parse_mode="HTML")

async def my_inventory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    with sqlite3.connect('bot_database.db') as conn:
        inv = conn.cursor().execute("SELECT roses, fruit_trees, fishes FROM inventory WHERE user_id=?", (u.id,)).fetchone()
    if inv:
        text = f"🎒 <b>مزرعتك يا {u.first_name}:</b>\n\n🌹 ورد جوري: {inv[0]}\n🍎 أشجار فواكه: {inv[1]}\n🐟 أسماك طازجة: {inv[2]}"
        await update.message.reply_text(text, parse_mode="HTML")

# ══════════════════════════════════════════════════════
# ☕ التفاعل الاجتماعي المتقدم (RP)
# ══════════════════════════════════════════════════════
async def social_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cmd = update.message.text.replace("/", "").split()[0]
    if not update.message.reply_to_message:
        await update.message.reply_text("⚠️ يجب الرد على شخص لتنفيذ هذا الأمر.")
        return
    
    sender = update.effective_user.first_name
    target = update.message.reply_to_message.from_user.first_name
    
    actions = {
        "tea": f"☕ صب <b>{sender}</b> كوب شاي عراقي مهيل لـ <b>{target}</b>. تفضل بالعافية!",
        "coffee": f"🫖 قدم <b>{sender}</b> فنجان قهوة عربية لـ <b>{target}</b>.",
        "slap": f"👋 ضرب <b>{sender}</b> كفاً قوياً لـ <b>{target}</b>! طاخ!",
        "hug": f"🫂 عانق <b>{sender}</b> صديقه <b>{target}</b> بحرارة.",
    }
    
    if cmd in actions:
        await update.message.reply_text(actions[cmd], parse_mode="HTML")

async def marry_system(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cmd = update.message.text.replace("/", "").split()[0]
    u1 = update.effective_user
    
    if cmd == "marry":
        if not update.message.reply_to_message:
            await update.message.reply_text("💍 للزواج، قم بالرد على الشخص المطلوب.")
            return
        u2 = update.message.reply_to_message.from_user
        if u1.id == u2.id:
            await update.message.reply_text("❌ لا يمكنك الزواج من نفسك!")
            return
            
        with sqlite3.connect('bot_database.db') as conn:
            c = conn.cursor()
            c.execute("UPDATE users SET partner_id = ? WHERE user_id=?", (u2.id, u1.id))
            c.execute("UPDATE users SET partner_id = ? WHERE user_id=?", (u1.id, u2.id))
            conn.commit()
        await update.message.reply_text(f"🎊 مبارك! تم إعلان زواج {u1.first_name} و {u2.first_name}.")
        
    elif cmd == "divorce":
        with sqlite3.connect('bot_database.db') as conn:
            c = conn.cursor()
            c.execute("UPDATE users SET partner_id = 0 WHERE user_id=?", (u1.id,))
            conn.commit()
        await update.message.reply_text("💔 تم الطلاق بنجاح. أنت الآن أعزب.")

# ══════════════════════════════════════════════════════
# 🎲 الألعاب السريعة والذكاء
# ══════════════════════════════════════════════════════
async def roll_dice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_dice()

async def luck_meter(update: Update, context: ContextTypes.DEFAULT_TYPE):
    luck = random.randint(0, 100)
    await update.message.reply_text(f"📊 نسبة حظك اليوم يا {update.effective_user.first_name} هي: %{luck}")

# ══════════════════════════════════════════════════════
# 🚀 محرك التشغيل
# ══════════════════════════════════════════════════════
def main():
    init_db()
    Thread(target=run_server, daemon=True).start()

    bot = Application.builder().token(BOT_TOKEN).build()

    # الأساسيات
    bot.add_handler(CommandHandler(["start", "help"], help_command))
    
    # الإدارة
    bot.add_handler(CommandHandler("kick", cmd_kick))
    bot.add_handler(CommandHandler("ban", cmd_ban))
    bot.add_handler(CommandHandler("mute", cmd_mute))
    bot.add_handler(CommandHandler("unmute", cmd_unmute))
    bot.add_handler(CommandHandler("clear", clear_msgs))
    bot.add_handler(CommandHandler("lock", lock_chat))
    bot.add_handler(CommandHandler("unlock", unlock_chat))
    
    # الاقتصاد
    bot.add_handler(CommandHandler("salary", daily_salary))
    bot.add_handler(CommandHandler(["balance"], my_balance))
    bot.add_handler(CommandHandler("deposit", deposit_money))
    
    # المحاكاة
    bot.add_handler(CommandHandler("farm", farming_game))
    bot.add_handler(CommandHandler("fish", fishing_game))
    bot.add_handler(CommandHandler("inv", my_inventory))
    
    # الاجتماعي والترفيه
    bot.add_handler(CommandHandler(["tea", "coffee", "slap", "hug"], social_action))
    bot.add_handler(CommandHandler(["marry", "divorce"], marry_system))
    bot.add_handler(CommandHandler("dice", roll_dice))
    bot.add_handler(CommandHandler("luck", luck_meter))

    print("✅ البوت العملاق يعمل الآن ومستعد لإدارة المجموعات!")
    bot.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()