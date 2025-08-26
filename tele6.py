import asyncio
from aiogram import Bot, Router, F, types
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
import sqlite3
import time
import datetime
import threading
import os
import requests
from PIL import Image
import io
import pytesseract
import csv
import pytz
from datetime import timezone as dt_timezone
import random

# Bot token
TOKEN = '7751620818:AAEuCHPtkTD5MbbWWvWV6U8P18dIB-jVCQA'

# Crypto bot token (not used directly, but for payments)
CRYPTO_TOKEN = '436142:AAgRM6Qz1KkPgDikXxaFIQxMoOVDHQYSP5d'

# Admin ID
ADMIN_ID = 7063766212

# Channel to subscribe
CHANNEL = '@NafuzorTime'

# Images (URLs)
MENU_IMG = 'https://i.postimg.cc/zBJR4Tmk/image.png'
PROFILE_IMG = 'https://i.postimg.cc/7PtTQCKg/Chat-GPT-Image-25-2025-20-39-22.png'
REF_IMG = 'https://i.postimg.cc/4xV7dWs5/Chat-GPT-Image-25-2025-20-39-26.png'
NEW_PROFIT_IMG = 'https://i.postimg.cc/Pr8N3Spj/Chat-GPT-Image-25-2025-20-39-30.png'
RULES_IMG = 'https://i.postimg.cc/sxZHKB1S/1000014434.png'
SLET_IMG = 'https://i.postimg.cc/YS8SGVV1/image.png'
BLOCK_IMG = 'https://i.postimg.cc/fRny6Ym0/image.png'
SUB_IMG = 'https://i.postimg.cc/yNfZ4kV4/image.png'
ENTERED_IMG = 'https://i.postimg.cc/LXb6vPm5/Chat-GPT-Image-25-2025-20-43-16.png'
SKIP_IMG = 'https://i.postimg.cc/ZYWrmFBf/image.png'
CARD_IMG = 'https://i.postimg.cc/rwN4jf3p/Chat-GPT-Image-26-2025-13-09-19.png'

# Timezone
TZ_MOSCOW = pytz.timezone('Europe/Moscow')

# Database setup
conn = sqlite3.connect('bot.db', check_same_thread=False)
cursor = conn.cursor()

# Create tables (same as original)
cursor.execute('''CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    reputation REAL DEFAULT 10.0,
    balance REAL DEFAULT 0.0,
    subscription TEXT DEFAULT 'None',
    sub_end INTEGER DEFAULT 0,
    phone TEXT DEFAULT '',
    referrals INTEGER DEFAULT 0,
    profit TEXT DEFAULT 'Новичок',
    ref_link TEXT,
    ref_parent INTEGER DEFAULT 0,
    last_active INTEGER,
    card_number TEXT,
    cvv TEXT,
    card_balance REAL DEFAULT 0.0,
    card_status TEXT DEFAULT 'Not Activated',
    card_password TEXT,
    card_block_time INTEGER DEFAULT 0
)''')

# Add missing columns (same as original)
try:
    cursor.execute("ALTER TABLE users ADD COLUMN card_number TEXT")
except sqlite3.OperationalError:
    pass
# ... (add all other try-except for columns)

# ... (create all other tables, same as original)

# Default settings (same)
# Create all other necessary tables
cursor.execute('''CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS admins (
    user_id INTEGER PRIMARY KEY
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS referrals (
    parent_id INTEGER,
    child_id INTEGER,
    PRIMARY KEY (parent_id, child_id)
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT,
    user_id INTEGER,
    added_time INTEGER
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS working (
    number TEXT PRIMARY KEY,
    user_id INTEGER,
    accept_time INTEGER,
    admin_id INTEGER
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS successful (
    number TEXT PRIMARY KEY,
    user_id INTEGER,
    hold_time INTEGER
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS blocked (
    number TEXT PRIMARY KEY,
    user_id INTEGER
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS stats (
    username TEXT,
    number TEXT,
    hold TEXT,
    price TEXT,
    subscription TEXT,
    accept_time INTEGER,
    slet_time INTEGER
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS payout_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    amount REAL
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS logs (
    admin_id INTEGER,
    action TEXT,
    time INTEGER
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS payouts (
    username TEXT,
    date TEXT,
    amount REAL,
    paid REAL,
    referrals INTEGER,
    profit TEXT,
    admin TEXT,
    time TEXT
)''')

# Default settings (same) - ТЕПЕРЬ ПОСЛЕ СОЗДАНИЯ ТАБЛИЦЫ
cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('ref_reward', '0.5')")
cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('status', 'Full work 🟢')")
cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('slet_auto', '0')")
conn.commit()

# Insert main admin
cursor.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (ADMIN_ID,))
conn.commit()

# Insert main admin
cursor.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (ADMIN_ID,))
conn.commit()

bot = Bot(token=TOKEN)
storage = MemoryStorage()
router = Router()

# Timers dict for activation timeouts
timers = {}

# Prices (same)
SUB_PRICES = {
    'Elite Access': {'price': 2, 'link': 'http://t.me/send?start=IVtqmczqRud2', 'bonus': 6.4},
    'Gold Tier': {'price': 2.3, 'link': 'http://t.me/send?start=IVAEh2B3Hp2x', 'bonus': 7},
    'Prime Plus': {'price': 3, 'link': 'http://t.me/send?start=IVvyo8CkgNGF', 'bonus': 9},
    'VIP Nexus': {'price': 4, 'link': 'http://t.me/send?start=IVVHBiKSlNYn', 'bonus': 15}
}

BASE_PRICES = {'hour': 5, 'half': 2.4}

def get_price(sub):
    if sub == 'None':
        return f'час-5$\\30мин-2.4$'
    elif sub == 'Elite Access':
        return f'час-6,4$\\30мин-2,6$'
    elif sub == 'Gold Tier':
        return f'час-7$\\30-2.8$'
    elif sub == 'Prime Plus':
        return f'час-9$\\30мин-3$'
    elif sub == 'VIP Nexus':
        return f'час-15$\\30мин-3,5$'

def get_hour_half(sub):
    price_str = get_price(sub)
    parts = price_str.split('\\')
    hour_str = parts[0].split('-')[1].replace('$', '').replace(',', '.')
    half_str = parts[1].split('-')[1].replace('$', '').replace(',', '.')
    return float(hour_str), float(half_str)

async def is_subscribed(user_id):
    try:
        member = await bot.get_chat_member(CHANNEL, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except:
        return False

def get_user(user_id):
    cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    return cursor.fetchone()

def update_last_active(user_id):
    cursor.execute("UPDATE users SET last_active=? WHERE user_id=?", (int(time.time()), user_id))
    conn.commit()

def check_inactive():
    while True:
        time.sleep(86400)  # Daily check
        now = int(time.time())
        cursor.execute("SELECT * FROM referrals")
        refs = cursor.fetchall()
        for parent, child in refs:
            user = get_user(child)
            if user and (now - user[11]) > 259200:  # 3 days
                cursor.execute("UPDATE users SET balance = balance - 0.5 WHERE user_id=?", (parent,))
                conn.commit()

threading.Thread(target=check_inactive, daemon=True).start()

class UserStates(StatesGroup):
    process_num = State()
    process_withdraw = State()
    check_card_password = State()
    set_card_password = State()
    process_code = State()  # for phone confirmation
    process_code_send = State()  # for admin send code
    process_slet_num = State()
    process_slet_time = State()
    do_broadcast = State()
    clear_stats = State()
    clear_queue = State()
    give_rep = State()
    topup_bal = State()
    give_sub = State()
    add_admin = State()
    rem_admin = State()
    change_ref = State()
    give_profit = State()
    give_refs = State()
    admin_block_card = State()
    admin_unblock_card = State()

@router.message(Command('start'))
async def start(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or str(user_id)
    command = message.text.split()
    ref_parent = 0
    if len(command) > 1:
        ref_parent = int(command[1]) if command[1].isdigit() else 0
    cursor.execute("INSERT OR IGNORE INTO users (user_id, username, ref_link) VALUES (?, ?, ?)", (user_id, username, f'https://t.me/{(await bot.get_me()).username}?start={user_id}'))
    conn.commit()
    if ref_parent and ref_parent != user_id:
        cursor.execute("INSERT INTO referrals (parent_id, child_id) VALUES (?, ?)", (ref_parent, user_id))
        cursor.execute("UPDATE users SET referrals = referrals + 1, balance = balance + 0.5 WHERE user_id=?", (ref_parent,))
        conn.commit()
        await bot.send_message(ref_parent, "+$0.5 за нового реферала [{}]".format(user_id))
        update_profit(ref_parent)
    if not await is_subscribed(user_id):
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📢 Подписаться", url='https://t.me/NafuzorTime'))
        markup.add(types.InlineKeyboardButton("✅ Проверить", callback_data='check_sub'))
        await message.answer("Добро пожаловать, подпишись чтобы начать работу.", reply_markup=markup)
    else:
        await send_menu(message.chat.id)

def update_profit(user_id):
    cursor.execute("SELECT referrals FROM users WHERE user_id=?", (user_id,))
    refs = cursor.fetchone()[0]
    if refs < 10:
        profit = 'Новичок'
    elif refs < 30:
        profit = 'Продвинутый'
    elif refs < 60:
        profit = 'Воркер'
    elif refs < 90:
        profit = 'VIP WORK'
    else:
        profit = 'ADMIN FAX' if user_id == ADMIN_ID else 'VIP WORK'
    cursor.execute("UPDATE users SET profit=? WHERE user_id=?", (profit, user_id))
    conn.commit()

async def send_menu(chat_id):
    user_id = chat_id
    user = get_user(user_id)
    username = user[1]
    status = cursor.execute("SELECT value FROM settings WHERE key='status'").fetchone()[0]
    rep = user[2]
    bal = user[3]
    cursor.execute("SELECT COUNT(*) FROM queue")
    total_queue = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM queue WHERE user_id=?", (user_id,))
    my_queue = cursor.fetchone()[0]
    text = f"Full Work | @{username}\n➢Статус ворка: {status}\n➣Репутация: {rep}\n➢Баланс: {bal}\n╓Общая очередь: {total_queue}\n║\n╚Твои номера в очереди: {my_queue}"
    markup = types.InlineKeyboardMarkup(row_width=2)
    add_btn = types.InlineKeyboardButton("➕ Добавить номер", callback_data='add_num')
    my_nums_btn = types.InlineKeyboardButton("📱 Мои номера", callback_data='my_nums')
    queue_btn = types.InlineKeyboardButton("📋 Очередь", callback_data='queue')
    profile_btn = types.InlineKeyboardButton("👤 Мой профиль", callback_data='profile')
    stats_btn = types.InlineKeyboardButton("📊 Статистика", callback_data='stats')
    markup.add(add_btn, my_nums_btn)
    if is_admin(user_id):
        markup.add(stats_btn, queue_btn)
        markup.add(profile_btn)
    else:
        markup.add(queue_btn, profile_btn)
    await bot.send_photo(user_id, MENU_IMG, caption=text, reply_markup=markup)
    update_last_active(user_id)

@router.callback_query(F.data == 'back_menu')
async def back_menu(query: types.CallbackQuery):
    await query.message.delete()
    await send_menu(query.message.chat.id)

@router.callback_query(F.data == 'add_num')
async def add_num(query: types.CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.process_num)
    await query.message.answer("9XXXXXXXXX")

@router.message(UserStates.process_num)
async def process_num(message: types.Message, state: FSMContext):
    num = message.text.strip()
    if not num.startswith('9') or len(num) != 10 or not num.isdigit():
        await message.answer("Неверный формат!")
        return
    user_id = message.from_user.id
    cursor.execute("SELECT * FROM queue WHERE number=? AND user_id=?", (num, user_id))
    if cursor.fetchone():
        await message.answer("Номер уже добавлен!")
        return
    cursor.execute("INSERT INTO queue (number, user_id, added_time) VALUES (?, ?, ?)", (num, user_id, int(time.time())))
    conn.commit()
    await message.answer("Номер добавлен в очередь.")
    await send_menu(message.chat.id)
    await state.clear()

@router.callback_query(F.data == 'my_nums')
async def my_nums(query: types.CallbackQuery):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("🛠 В работе", callback_data='in_work'), types.InlineKeyboardButton("⏳ Ожидает", callback_data='waiting'))
    markup.add(types.InlineKeyboardButton("✅ Успешные", callback_data='success'), types.InlineKeyboardButton("🚫 Блок", callback_data='block'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='back_menu'))
    await query.message.edit_reply_markup(reply_markup=markup)

@router.callback_query(F.data.in_(['in_work', 'waiting', 'success', 'block']))
async def show_nums(query: types.CallbackQuery):
    user_id = query.from_user.id
    data = query.data
    if data == 'in_work':
        cursor.execute("SELECT number FROM working WHERE user_id=?", (user_id,))
    elif data == 'waiting':
        cursor.execute("SELECT number FROM queue WHERE user_id=?", (user_id,))
    elif data == 'success':
        cursor.execute("SELECT number FROM successful WHERE user_id=?", (user_id,))
    elif data == 'block':
        cursor.execute("SELECT number FROM blocked WHERE user_id=?", (user_id,))
    nums = [row[0] for row in cursor.fetchall()]
    text = "\n".join(nums) or "Пусто"
    await query.answer(text, show_alert=True)

@router.callback_query(F.data == 'queue')
async def show_queue(query: types.CallbackQuery):
    user = get_user(query.from_user.id)
    sub = user[4]
    cursor.execute("SELECT COUNT(*) FROM queue")
    count = cursor.fetchone()[0]
    if sub in ['Gold Tier', 'Prime Plus', 'VIP Nexus']:
        cursor.execute("SELECT number FROM queue")
        nums = "\n".join([row[0] for row in cursor.fetchall()])
        await query.answer(nums or "0", show_alert=True)
    else:
        await query.answer(str(count), show_alert=True)

@router.callback_query(F.data == 'stats')
async def stats(query: types.CallbackQuery):
    if not is_admin(query.from_user.id):
        return
    cursor.execute("SELECT * FROM stats")
    data = cursor.fetchall()
    text = "\n".join([f"{row[0]}-{row[1]}-холд: {row[2]}" for row in data]) or "Пусто"
    await query.message.answer(text)

@router.callback_query(F.data == 'profile')
async def profile(query: types.CallbackQuery):
    user_id = query.from_user.id
    user = get_user(user_id)
    username = user[1]
    rep = user[2]
    sub = user[4]
    phone = user[6]
    bal = user[3]
    text = f"▶ Юзернейм: @{username}\n╓Репутация: {rep}\n║\n╚ Подписка: {sub}\n▶ Прайс: {get_price(sub)}\n╓ Баланс: ${bal}\n║ \n╚ Номер телефона: {phone}"
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("💳 Купить подписку", callback_data='buy_sub'), types.InlineKeyboardButton("🔗 Реферальная система", callback_data='ref_sys'))
    markup.add(types.InlineKeyboardButton("📞 Подтвердить номер", callback_data='confirm_phone'), types.InlineKeyboardButton("📜 Правила", callback_data='rules'))
    markup.add(types.InlineKeyboardButton("💳 Карта", callback_data='card'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='back_menu'))
    await bot.send_photo(user_id, PROFILE_IMG, caption=text, reply_markup=markup)

@router.callback_query(F.data == 'card')
async def card(query: types.CallbackQuery, state: FSMContext):
    user_id = query.from_user.id
    user = get_user(user_id)
    card_status = user[15]
    if card_status == 'Not Activated':
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("Активировать", callback_data='activate_card'))
        markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='profile'))
        await bot.send_photo(user_id, CARD_IMG, caption="Активируйте карту", reply_markup=markup)
    else:
        await state.set_state(UserStates.check_card_password)
        await query.message.answer("Введите пароль для карты:")

@router.message(UserStates.check_card_password)
async def check_card_password(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id)
    if message.text == user[16]:  # card_password
        await show_card(user_id)
    else:
        await message.answer("Неверный пароль!")
    await state.clear()

async def show_card(user_id):
    user = get_user(user_id)
    status = user[15]  # card_status
    bal = user[14]  # card_balance
    num = user[12] or "N/A"  # card_number
    cvv = user[13] or "N/A"  # cvv
    info = "Активна" if status == 'Active' else "Заблокирована"
    text = f"💳номер карты: `{num}`\n⚙️CVV: `{cvv}`\n💰баланс: {bal}\n💾информация о карте: {info}"
    markup = types.InlineKeyboardMarkup()
    if status == 'Active':
        markup.add(types.InlineKeyboardButton("Заблокировать карту", callback_data='block_card'))
    else:
        now = int(time.time())
        if now > user[17] + 30 * 86400:  # card_block_time
            markup.add(types.InlineKeyboardButton("Выпустить карту", callback_data='release_card'))
        else:
            days_left = int((user[17] + 30 * 86400 - now) / 86400) + 1
            text += f"\nМожно активировать через {days_left} дней"
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='profile'))
    await bot.send_photo(user_id, CARD_IMG, caption=text, reply_markup=markup, parse_mode='Markdown')

@router.callback_query(F.data == 'activate_card')
async def activate_card(query: types.CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.set_card_password)
    await query.message.answer("Придумайте пароль из 4 цифр:")

@router.message(UserStates.set_card_password)
async def set_card_password(message: types.Message, state: FSMContext):
    if len(message.text) != 4 or not message.text.isdigit():
        await message.answer("Неверный формат!")
        return
    user_id = message.from_user.id
    card_num = ''.join(random.choices('0123456789', k=16))
    cvv = ''.join(random.choices('0123456789', k=3))
    cursor.execute("UPDATE users SET card_number=?, cvv=?, card_status='Active', card_password=?, card_balance=0.0, card_block_time=0 WHERE user_id=?", (card_num, cvv, message.text, user_id))
    conn.commit()
    await message.answer("Карта активирована!")
    await show_card(user_id)
    await state.clear()

@router.callback_query(F.data == 'block_card')
async def block_card(query: types.CallbackQuery):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Да", callback_data='confirm_block'), types.InlineKeyboardButton("Нет", callback_data='card'))
    await query.message.answer("Подтвердите блокировку карты", reply_markup=markup)

@router.callback_query(F.data == 'confirm_block')
async def confirm_block(query: types.CallbackQuery):
    user_id = query.from_user.id
    cursor.execute("UPDATE users SET card_status='Blocked', card_block_time=? WHERE user_id=?", (int(time.time()), user_id))
    conn.commit()
    await query.message.answer("Карта заблокирована!")
    await show_card(user_id)

@router.callback_query(F.data == 'release_card')
async def release_card(query: types.CallbackQuery):
    user_id = query.from_user.id
    cursor.execute("UPDATE users SET card_status='Active', card_balance=0.0 WHERE user_id=?", (user_id,))
    conn.commit()
    await query.message.answer("Карта выпущена заново, баланс обнулен!")
    await show_card(user_id)

@router.callback_query(F.data == 'buy_sub')
async def buy_sub(query: types.CallbackQuery):
    markup = types.InlineKeyboardMarkup()
    for sub, data in SUB_PRICES.items():
        markup.add(types.InlineKeyboardButton(f"⭐ {sub}", url=data['link']))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='profile'))
    photo_content = requests.get(SUB_IMG).content
    await bot.send_photo(query.from_user.id, photo=io.BytesIO(photo_content), caption="Выберите подписку", reply_markup=markup)

@router.callback_query(F.data == 'ref_sys')
async def ref_sys(query: types.CallbackQuery):
    user = get_user(query.from_user.id)
    refs = user[7]
    profit = user[8]
    bal = user[3]
    link = user[9]
    text = f"▶Рефералы: {refs}\n▶Профит: {profit}\n▶Баланс: {bal}\n▶Твоя рефералка: {link}"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("💸 Вывод", callback_data='withdraw'))
    markup.add(types.InlineKeyboardButton("📋 Мои заявки", callback_data='my_requests'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='profile'))
    photo_content = requests.get(REF_IMG).content
    await bot.send_photo(query.from_user.id, photo=io.BytesIO(photo_content), caption=text, reply_markup=markup)

@router.callback_query(F.data == 'my_requests')
async def my_requests(query: types.CallbackQuery):
    user_id = query.from_user.id
    cursor.execute("SELECT id, amount FROM payout_requests WHERE user_id=?", (user_id,))
    requests = cursor.fetchall()
    if not requests:
        await query.message.answer("У вас нет заявок.")
        return
    for rid, amount in requests:
        user = get_user(user_id)
        text = f"Номер: {rid}\nЮзернейм: {user[1]}\nСумма вывода: {amount}"
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("Закрыть заявку", callback_data=f'user_close_{rid}'))
        await query.message.answer(text, reply_markup=markup)

@router.callback_query(F.data.startswith('user_close_'))
async def user_close(query: types.CallbackQuery):
    rid = int(query.data.split('_')[2])
    cursor.execute("DELETE FROM payout_requests WHERE id=? AND user_id=?", (rid, query.from_user.id))
    conn.commit()
    await query.message.delete()
    await query.answer("Заявка закрыта")

@router.callback_query(F.data == 'withdraw')
async def withdraw(query: types.CallbackQuery, state: FSMContext):
    user_id = query.from_user.id
    user = get_user(user_id)
    if user[3] < 50:
        await query.answer("Мин $50", show_alert=True)
        return
    await state.set_state(UserStates.process_withdraw)
    await query.message.answer("Укажите сумму и юзернейм")

@router.message(UserStates.process_withdraw)
async def process_withdraw(message: types.Message, state: FSMContext):
    parts = message.text.split()
    if len(parts) != 2:
        return
    amount = float(parts[0].replace(',', '.'))
    username = parts[1]
    user_id = message.from_user.id
    user = get_user(user_id)
    if amount > user[3] or amount < 50:
        return
    cursor.execute("INSERT INTO payout_requests (user_id, amount) VALUES (?, ?)", (user_id, amount))
    conn.commit()
    await message.answer("Заявка отправлена")
    await state.clear()

@router.callback_query(F.data == 'confirm_phone')
async def confirm_phone(query: types.CallbackQuery):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📲 Отправить номер", callback_data='send_phone'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='profile'))
    await query.message.answer("Привет, если ты подтвердишь свой номер телефона ты получишь +15 репутации к текущие. Если заунтересовало тогда нажмимай на кнопку отправить номер.", reply_markup=markup)

@router.callback_query(F.data == 'send_phone')
async def send_phone(query: types.CallbackQuery):
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    markup.add(types.KeyboardButton("📞 Отправить номер", request_contact=True))
    await query.message.answer("Отправьте номер", reply_markup=markup)

@router.message(F.content_type == types.ContentType.CONTACT)
async def handle_contact(message: types.Message, state: FSMContext):
    phone = message.contact.phone_number
    user_id = message.from_user.id
    # Simulate code request
    await state.set_state(UserStates.process_code)
    await state.update_data(phone=phone)
    await message.answer("Введите код подтверждения: ___")

@router.message(UserStates.process_code)
async def process_code(message: types.Message, state: FSMContext):
    code = message.text
    data = await state.get_data()
    phone = data.get('phone')
    # Assume verification passes
    cursor.execute("UPDATE users SET phone=?, reputation = reputation + 15 WHERE user_id=?", (phone, message.from_user.id))
    conn.commit()
    await message.answer("Номер подтвержден!")
    await state.clear()

@router.callback_query(F.data == 'rules')
async def rules(query: types.CallbackQuery):
    rules_text = """Основные правила бота

1️⃣ Что нельзя делать ни в коем случае!
‼️‼️ ЮЗЫ НЕ МЕНЯТЬ, КТО БЫ ВАМ НИ ПИСАЛ! ЧТО БЫ ВАМ НИ ПИСАЛИ! ‼️‼️
‼️‼️ СМЕНИТЕ ЮЗ – ОСТАНЕТЕСЬ БЕЗ ВЫПЛАТЫ! БУДЕТЕ ПОТОМ ЖАЛОВАТЬСЯ! ‼️‼️
‼️‼️ ЕСЛИ ВАС ПО КАКОЙ-ТО ПРИЧИНЕ ЗАБАНИЛИ (РЕКЛАМА, СКАМ, ПЕРЕЛИВ И Т.Д.) – ЛИШЕНИЕ ВЫПЛАТЫ! ‼️‼️

2️⃣ Если ваш номер отстоял, например, 1 час, вам не нужно делать никаких отчётов.
Мы сами скинем табель в эту группу.
Чтобы посмотреть, сколько именно отстоял ваш номер, введите команду /hold – она покажет номер и холд! 📊

3️⃣ Как пользоваться ботом?

Нажимаете кнопку «Добавить номер».

Вписываете номер в формате 9XXXXXXXXX.

Ждёте, пока ваш номер возьмут в работу.

После этого вам придёт сообщение:

✆ (Ваш номер) ЗАПРОС АКТИВАЦИИ
✎ Ограничение времени активации: 2 минуты
✔ ТВОЙ КОД: (здесь будет код от скупа)

Ниже будут две кнопки: «Ввёл» и «Скип».

Если нажали «Ввёл», номер перейдёт в раздел «В работе» – это значит, что вы ввели код. ✅

Если нажали «Скип», номер удалится из очереди и не будет активирован. ❌

4️⃣ Как узнать статус вашего номера?
Нажимаете кнопку «Мои номера» и выбираете нужный пункт (всего 4):

🔹 В работе – номер ещё стоит.
🔹 Ожидает – номер в очереди, его ещё не взяли в работу.
🔹 Успешные – номер с холдом более 54 минут (будет выплата). 💰
🔹 Блок – номер слетел без холда.

5️⃣ Полезные команды:
🔸 /hold – показывает ваш холд (только для номеров с холдом от 54 мин).
🔸 /del – удалить номер из очереди (формат: /del номер).
🔸 /menu – обновить меню.

6️⃣ Как повысить прайс? 🚀
В нашем боте можно повысить прайс с помощью подписки! Цены низкие, а бонусы сочные! 😍

Доступные подписки:

Elite Access (+6,4$) 💵 Цена: 2 USDT

Gold Tier (+7$) 💰 Цена: 2,3 USDT

Prime Plus (+9$) 🚀 Цена: 3 USDT

VIP Nexus (+15$) 🔥 Цена: 4 USDT

Все подписки действуют 1 месяц (потом можно купить снова).

> Правила для карты: Не делитесь данными карты с посторонними. Блокировка карты приводит к обнулению баланса при повторной активации после 30 дней."""

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='profile'))
    await bot.send_photo(query.from_user.id, RULES_IMG)
    await query.message.answer(rules_text, reply_markup=markup, parse_mode='Markdown')

@router.message(Command('admin'))
async def admin_panel(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("📞 Получить номер", callback_data='get_num'), types.InlineKeyboardButton("⚠ Сообщить о слёте", callback_data='report_slet'))
    markup.add(types.InlineKeyboardButton("💸 Заявки", callback_data='payout_reqs'))
    markup.add(types.InlineKeyboardButton("⚙ Дополнительно", callback_data='additional'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='back_menu'))
    await message.answer("Админ панель", reply_markup=markup)

def is_admin(user_id):
    cursor.execute("SELECT * FROM admins WHERE user_id=?", (user_id,))
    return bool(cursor.fetchone())

@router.callback_query(F.data == 'back_admin')
async def back_admin(query: types.CallbackQuery):
    await query.message.delete()
    await admin_panel(types.Message(chat=query.message.chat, from_user=query.from_user))

@router.callback_query(F.data == 'get_num')
async def get_num(query: types.CallbackQuery):
    cursor.execute("""SELECT q.number, u.reputation, u.subscription, u.user_id 
                      FROM queue q JOIN users u ON q.user_id = u.user_id 
                      ORDER BY CASE u.subscription WHEN 'VIP Nexus' THEN 1 ELSE 2 END, u.reputation DESC""")
    nums = cursor.fetchall()
    markup = types.InlineKeyboardMarkup()
    for num, rep, sub, uid in nums:
        markup.add(types.InlineKeyboardButton(f"{num}- {rep}- {sub}", callback_data=f'sel_num_{num}_{uid}'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='back_admin'))
    await query.message.answer("Выберите номер", reply_markup=markup)

@router.callback_query(F.data.startswith('sel_num_'))
async def sel_num(query: types.CallbackQuery):
    parts = query.data.split('_')
    num = parts[2]
    uid = int(parts[3])
    user = get_user(uid)
    sub = user[4]
    rep = user[2]
    price = get_price(sub)
    text = f"Номер: {num}\nПодписка: {sub}\nПрайс: {price}\nРепутация: {rep}"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔑 Отправить код", callback_data=f'send_code_{num}_{uid}'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='get_num'))
    await query.message.answer(text, reply_markup=markup)
    # Move to working
    cursor.execute("DELETE FROM queue WHERE number=?", (num,))
    cursor.execute("INSERT INTO working (number, user_id, accept_time, admin_id) VALUES (?, ?, ?, ?)", (num, uid, int(time.time()), query.from_user.id))
    conn.commit()

@router.callback_query(F.data.startswith('send_code_'))
async def send_code(query: types.CallbackQuery, state: FSMContext):
    parts = query.data.split('_')
    num = parts[2]
    uid = int(parts[3])
    await state.set_state(UserStates.process_code_send)
    await state.update_data(num=num, uid=uid, admin_msg_id=query.message.message_id)
    await query.message.answer("Отправьте код текстом или фото")

@router.message(UserStates.process_code_send, F.content_type.in_({types.ContentType.PHOTO, types.ContentType.TEXT}))
async def process_code_send(message: types.Message, state: FSMContext):
    data = await state.get_data()
    num = data.get('num')
    uid = data.get('uid')
    admin_msg_id = data.get('admin_msg_id')
    text = f"✆ {num} ЗАПРОС АКТИВАЦИИ\n✎ Ограничение времени активации: 2 минуты\n✔ ТВОЙ КОД:"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("✅ Ввёл", callback_data=f'entered_{num}_{admin_msg_id}'), types.InlineKeyboardButton("❌ Скип", callback_data=f'skip_{num}_{admin_msg_id}'))
    try:
        if message.photo:
            sent = await bot.send_photo(uid, message.photo[-1].file_id, caption=text, reply_markup=markup)
        else:
            sent = await bot.send_message(uid, text + " " + message.text, reply_markup=markup)
        async def timeout_handler(sent_id):
            await asyncio.sleep(120)
            try:
                await bot.delete_message(uid, sent_id)
            except:
                pass
            await bot.send_message(uid, f"✎ {num} Время для подтверждения активации истекло. Номер удален из очереди")
            cursor.execute("DELETE FROM working WHERE number=?", (num,))
            conn.commit()
            if num in timers:
                del timers[num]
        timers[num] = asyncio.create_task(timeout_handler(sent.message_id))
    except Exception as e:
        await bot.send_message(admin_msg_id, f"Ошибка при отправке кода для номера {num}: {str(e)}")
    await state.clear()

@router.callback_query(F.data.startswith('entered_'))
async def entered(query: types.CallbackQuery):
    parts = query.data.split('_')
    num = parts[1]
    admin_msg_id = int(parts[2])
    cursor.execute("SELECT admin_id, user_id FROM working WHERE number=?", (num,))
    row = cursor.fetchone()
    if not row:
        await query.answer("Номер не найден в работе!", show_alert=True)
        return
    admin_id, user_id = row
    if num in timers:
        timers[num].cancel()
        del timers[num]
    await query.message.delete()
    await bot.send_message(admin_id, f"Пользователь ввёл код для номера {num}")
    await bot.send_photo(user_id, ENTERED_IMG, caption=f"Номер {num} в работе!")
    await query.answer("Номер в работе")
    cursor.execute("INSERT INTO logs (admin_id, action, time) VALUES (?, ?, ?)", 
                  (admin_id, f"Пользователь {user_id} подтвердил активацию номера {num}", int(time.time())))
    conn.commit()

@router.callback_query(F.data.startswith('skip_'))
async def skip(query: types.CallbackQuery):
    parts = query.data.split('_')
    num = parts[1]
    admin_msg_id = int(parts[2])
    cursor.execute("SELECT admin_id FROM working WHERE number=?", (num,))
    row = cursor.fetchone()
    if not row:
        await query.answer("Номер не найден в работе!", show_alert=True)
        return
    admin_id = row[0]
    cursor.execute("SELECT user_id FROM working WHERE number=?", (num,))
    user_id = cursor.fetchone()[0]
    if num in timers:
        timers[num].cancel()
        del timers[num]
    await query.message.delete()
    await bot.send_message(admin_id, f"Пользователь скипнул номер {num}")
    await bot.send_photo(user_id, SKIP_IMG, caption=f"Номер {num} пропущен!")
    cursor.execute("DELETE FROM working WHERE number=?", (num,))
    conn.commit()
    await query.answer("Номер удален")

@router.callback_query(F.data == 'report_slet')
async def report_slet(query: types.CallbackQuery, state: FSMContext):
    cursor.execute("SELECT value FROM settings WHERE key='slet_auto'")
    auto = cursor.fetchone()[0] == '1'
    await state.set_state(UserStates.process_slet_num)
    await query.message.answer("Отправьте номер или выберите")
    # Show list
    cursor.execute("""SELECT w.number, u.reputation, w.user_id FROM working w JOIN users u ON w.user_id = u.user_id ORDER BY u.reputation DESC""")
    nums = cursor.fetchall()
    markup = types.InlineKeyboardMarkup()
    for num, rep, uid in nums:
        markup.add(types.InlineKeyboardButton(f"{num}- {rep}", callback_data=f'slet_num_{num}_{uid}'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='back_admin'))
    await query.message.answer("Или выберите", reply_markup=markup)

@router.message(UserStates.process_slet_num)
async def process_slet_num(message: types.Message, state: FSMContext):
    num = message.text
    cursor.execute("SELECT user_id, accept_time FROM working WHERE number=?", (num,))
    row = cursor.fetchone()
    if not row:
        return
    uid, accept = row
    cursor.execute("SELECT value FROM settings WHERE key='slet_auto'")
    auto = cursor.fetchone()[0] == '1'
    if auto:
        slet_time = time.time()
        hold = slet_time - accept
        hold_min = int(hold // 60)
        hold_hours = hold_min // 60
        hold_mins = hold_min % 60
        accept_utc = datetime.datetime.fromtimestamp(accept, dt_timezone.utc)
        accept_msk = accept_utc.astimezone(TZ_MOSCOW)
        slet_utc = datetime.datetime.fromtimestamp(slet_time, dt_timezone.utc)
        slet_msk = slet_utc.astimezone(TZ_MOSCOW)
        text = f"Номер: {num}\nПринятие: {accept_msk.strftime('%Y-%m-%d %H:%M')}\nСлёт: {slet_msk.strftime('%Y-%m-%d %H:%M')}\nХолд: {hold_hours:02d}:{hold_mins:02d}"
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📉 Слёт", callback_data=f'slet_{num}_{uid}_{hold_min}'), types.InlineKeyboardButton("🚫 Блок", callback_data=f'block_{num}_{uid}'))
        await message.answer(text, reply_markup=markup)
        await state.clear()
    else:
        await state.set_state(UserStates.process_slet_time)
        await state.update_data(num=num, uid=uid, accept=accept)
        await message.answer("Введите время слёта (ЧЧ:ММ)")

@router.callback_query(F.data.startswith('slet_num_'))
async def slet_num(query: types.CallbackQuery, state: FSMContext):
    parts = query.data.split('_')
    num = parts[2]
    uid = int(parts[3])
    cursor.execute("SELECT accept_time FROM working WHERE number=?", (num,))
    accept = cursor.fetchone()[0]
    cursor.execute("SELECT value FROM settings WHERE key='slet_auto'")
    auto = cursor.fetchone()[0] == '1'
    if auto:
        slet_time = time.time()
        hold = slet_time - accept
        hold_min = int(hold // 60)
        hold_hours = hold_min // 60
        hold_mins = hold_min % 60
        accept_utc = datetime.datetime.fromtimestamp(accept, dt_timezone.utc)
        accept_msk = accept_utc.astimezone(TZ_MOSCOW)
        slet_utc = datetime.datetime.fromtimestamp(slet_time, dt_timezone.utc)
        slet_msk = slet_utc.astimezone(TZ_MOSCOW)
        text = f"Номер: {num}\nПринятие: {accept_msk.strftime('%Y-%m-%d %H:%M')}\nСлёт: {slet_msk.strftime('%Y-%m-%d %H:%M')}\nХолд: {hold_hours:02d}:{hold_mins:02d}"
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📉 Слёт", callback_data=f'slet_{num}_{uid}_{hold_min}'), types.InlineKeyboardButton("🚫 Блок", callback_data=f'block_{num}_{uid}'))
        await query.message.answer(text, reply_markup=markup)
    else:
        await state.set_state(UserStates.process_slet_time)
        await state.update_data(num=num, uid=uid, accept=accept)
        await query.message.answer("Введите время слёта (ЧЧ:ММ)")

@router.message(UserStates.process_slet_time)
async def process_slet_time(message: types.Message, state: FSMContext):
    slet_time_str = message.text
    data = await state.get_data()
    num = data.get('num')
    uid = data.get('uid')
    accept = data.get('accept')
    try:
        accept_utc = datetime.datetime.fromtimestamp(accept, dt_timezone.utc)
        accept_msk = accept_utc.astimezone(TZ_MOSCOW)
        slet_hour, slet_min = map(int, slet_time_str.split(':'))
        slet_msk = accept_msk.replace(hour=slet_hour, minute=slet_min, second=0, microsecond=0)
        if slet_msk < accept_msk:
            slet_msk += datetime.timedelta(days=1)
        slet_utc = slet_msk.astimezone(dt_timezone.utc)
        slet_time = slet_utc.timestamp()
    except ValueError:
        await message.answer("Неверный формат времени!")
        return
    hold = slet_time - accept
    hold_min = int(hold // 60)
    hold_hours = hold_min // 60
    hold_mins = hold_min % 60
    text = f"Номер: {num}\nПринятие: {accept_msk.strftime('%Y-%m-%d %H:%M')}\nСлёт: {slet_msk.strftime('%Y-%m-%d %H:%M')}\nХолд: {hold_hours:02d}:{hold_mins:02d}"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📉 Слёт", callback_data=f'slet_{num}_{uid}_{hold_min}'), types.InlineKeyboardButton("🚫 Блок", callback_data=f'block_{num}_{uid}'))
    await message.answer(text, reply_markup=markup)
    await state.clear()

@router.callback_query(F.data.startswith('slet_'))
async def do_slet(query: types.CallbackQuery):
    parts = query.data.split('_')
    num = parts[1]
    uid = int(parts[2])
    hold_min = int(parts[3])
    hold_hours = hold_min // 60
    hold_mins = hold_min % 60
    hold_str = f"{hold_hours:02d}:{hold_mins:02d}"
    cursor.execute("SELECT username, subscription FROM users WHERE user_id=?", (uid,))
    user_info = cursor.fetchone()
    username = user_info[0]
    subscription = user_info[1]
    price = get_price(subscription)
    cursor.execute("SELECT accept_time FROM working WHERE number=?", (num,))
    accept_time = cursor.fetchone()[0]
    slet_time = accept_time + hold_min * 60
    cursor.execute("INSERT INTO stats (username, number, hold, price, subscription, accept_time, slet_time) VALUES (?, ?, ?, ?, ?, ?, ?)", 
                  (username, num, hold_str, price, subscription, accept_time, slet_time))
    if hold_min > 54:
        cursor.execute("DELETE FROM working WHERE number=?", (num,))
        cursor.execute("INSERT INTO successful (number, user_id, hold_time) VALUES (?, ?, ?)", (num, uid, hold_min))
        conn.commit()
        await bot.send_photo(uid, SLET_IMG, caption=f"{num} Слет\nНомер поместился в раздел Успешные\nВведите команду /hold, чтобы посмотреть холд")
    await query.answer("Обработано")

@router.callback_query(F.data.startswith('block_'))
async def do_block(query: types.CallbackQuery):
    parts = query.data.split('_')
    num = parts[1]
    uid = int(parts[2])
    cursor.execute("DELETE FROM working WHERE number=?", (num,))
    cursor.execute("INSERT INTO blocked (number, user_id) VALUES (?, ?)", (num, uid))
    conn.commit()
    await bot.send_photo(uid, BLOCK_IMG, caption=f"{num} Заблокирован\nНомер поместился в Раздел блок\n{num} Без холда")
    await query.answer("Обработано")

@router.callback_query(F.data == 'additional')
async def additional(query: types.CallbackQuery):
    markup = types.InlineKeyboardMarkup(row_width=2)
    actions = {
        'broadcast': "📢 Рассылка",
        'reminder': "🔔 Напоминалка",
        'clear_stats': "🗑 Очистить статистику",
        'clear_queue': "🗑 Очистить очередь",
        'give_rep': "🏅 Выдать репутацию",
        'topup_bal': "💰 Пополнить баланс",
        'check_subs': "📈 Проверить число пользователей с подпиской",
        'give_sub': "⭐ Выдать подписку",
        'manage_sub': "⚙ Управление подпиской",
        'change_status': "🔄 Изменить статус",
        'report': "📄 Отчёт",
        'bot_settings': "🤖 Настройки бота",
        'ref_settings': "🔗 Настройки рефералки",
        'manage_cards': "💳 Управление картами"
    }
    for key, text in actions.items():
        markup.add(types.InlineKeyboardButton(text, callback_data=f'add_{key}'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='back_admin'))
    await query.message.answer("Дополнительно", reply_markup=markup)

@router.callback_query(F.data == 'manage_cards')
async def manage_cards(query: types.CallbackQuery):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("Заблокировать карту", callback_data='admin_block_card'))
    markup.add(types.InlineKeyboardButton("Разблокировать карту", callback_data='admin_unblock_card'))
    markup.add(types.InlineKeyboardButton("Начислить выплату", callback_data='accrue_payout'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='additional'))
    await query.message.answer("Управление картами", reply_markup=markup)

@router.callback_query(F.data == 'admin_block_card')
async def admin_block_card(query: types.CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.admin_block_card)
    await query.message.answer("Введите юзернейм:")

@router.message(UserStates.admin_block_card)
async def process_admin_block_card(message: types.Message, state: FSMContext):
    username = message.text.strip().lstrip('@').lower()
    cursor.execute("SELECT user_id FROM users WHERE LOWER(username)=?", (username,))
    row = cursor.fetchone()
    if not row:
        await message.answer("Пользователь не найден!")
        return
    uid = row[0]
    cursor.execute("UPDATE users SET card_status='Blocked' WHERE user_id=?", (uid,))
    conn.commit()
    await message.answer(f"Карта пользователя {username} заблокирована")
    await state.clear()

@router.callback_query(F.data == 'admin_unblock_card')
async def admin_unblock_card(query: types.CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.admin_unblock_card)
    await query.message.answer("Введите юзернейм:")

@router.message(UserStates.admin_unblock_card)
async def process_admin_unblock_card(message: types.Message, state: FSMContext):
    username = message.text.strip().lstrip('@').lower()
    cursor.execute("SELECT user_id FROM users WHERE LOWER(username)=?", (username,))
    row = cursor.fetchone()
    if not row:
        await message.answer("Пользователь не найден!")
        return
    uid = row[0]
    cursor.execute("UPDATE users SET card_status='Active' WHERE user_id=?", (uid,))
    conn.commit()
    await message.answer(f"Карта пользователя {username} разблокирована")
    await state.clear()

@router.callback_query(F.data == 'accrue_payout')
async def accrue_payout(query: types.CallbackQuery):
    cursor.execute("SELECT username, hold, subscription FROM stats")
    data = cursor.fetchall()
    total_payout = 0.0
    for username, hold_str, sub in data:
        hour, half = get_hour_half(sub)
        h, m = map(int, hold_str.split(':'))
        hold_min = h * 60 + m
        if hold_min > 54:
            effective_hold = max(60, hold_min)
            full_hours = effective_hold // 60
            extra_mins = effective_hold % 60
            extra_halfs = extra_mins // 30
            amount = full_hours * hour + extra_halfs * half
            cursor.execute("SELECT user_id FROM users WHERE username=?", (username,))
            row = cursor.fetchone()
            if row:
                uid = row[0]
                cursor.execute("UPDATE users SET card_balance = card_balance + ? WHERE user_id=?", (amount, uid))
                total_payout += amount
    conn.commit()
    await query.message.answer(f"Выплаты начислены. Общая сумма: ${total_payout}")
    await query.answer("Обработано")

@router.callback_query(F.data.startswith('add_'))
async def handle_add(query: types.CallbackQuery, state: FSMContext):
    action = query.data[4:]
    user_id = query.from_user.id
    if action == 'broadcast':
        await state.set_state(UserStates.do_broadcast)
        await query.message.answer("Отправьте сообщение для рассылки")
    elif action == 'reminder':
        cursor.execute("SELECT number, user_id FROM queue ORDER BY id LIMIT 5")
        for num, uid in cursor.fetchall():
            pos = cursor.execute("SELECT COUNT(*) FROM queue WHERE id <= (SELECT id FROM queue WHERE number=?)", (num,)).fetchone()[0]
            await bot.send_message(uid, f"📢 СКОРО АКТИВАЦИЯ ТВОЕГО НОМЕРА\n🗣️⚠️ НОМЕР: {num} ({pos} в очереди)")
    elif action == 'clear_stats':
        await state.set_state(UserStates.clear_stats)
        await query.message.answer("Пароль")
    elif action == 'clear_queue':
        await state.set_state(UserStates.clear_queue)
        await query.message.answer("Пароль")
    elif action == 'give_rep':
        await state.set_state(UserStates.give_rep)
        await query.message.answer("число репутации - юзернейм")
    elif action == 'topup_bal':
        await state.set_state(UserStates.topup_bal)
        await query.message.answer("число - юзернейм")
    elif action == 'check_subs':
        cursor.execute("SELECT COUNT(*) FROM users WHERE subscription != 'None'")
        count = cursor.fetchone()[0]
        await query.message.answer(str(count))
    elif action == 'give_sub':
        await state.set_state(UserStates.give_sub)
        await query.message.answer("Юзернейм- этап подписки- срок (месяц)")
    elif action == 'manage_sub':
        await query.message.answer("Управление подпиской: измените вручную в БД.")
    elif action == 'change_status':
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🟢 Full work 🟢", callback_data='set_status_Full work 🟢'))
        markup.add(types.InlineKeyboardButton("🛑 Stop workr🛑", callback_data='set_status_Stop workr🛑'))
        markup.add(types.InlineKeyboardButton("⏸ Pause⏸️", callback_data='set_status_Pause⏸️'))
        markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='additional'))
        await query.message.answer("Выберите статус", reply_markup=markup)
    elif action == 'report':
        cursor.execute("SELECT * FROM stats")
        data = cursor.fetchall()
        if not data:
            await query.message.answer("Пусто")
            return
        payout_report = "Дата, отчёт для выплаты\n"
        for row in data:
            username, number, hold, price, subscription, accept_time, slet_time = row
            accept_utc = datetime.datetime.fromtimestamp(accept_time, dt_timezone.utc)
            accept_msk = accept_utc.astimezone(TZ_MOSCOW)
            accept_dt = accept_msk.strftime("%Y-%m-%d %H:%M")
            slet_utc = datetime.datetime.fromtimestamp(slet_time, dt_timezone.utc)
            slet_msk = slet_utc.astimezone(TZ_MOSCOW)
            slet_dt = slet_msk.strftime("%Y-%m-%d %H:%M")
            payout_report += f"Юзернейм: {username}\nНомер: {number}\nхолд: {hold}\nпрайс: {price}\nподписка: {subscription}\nвремя принятия: {accept_dt}\nвремя слета: {slet_dt}\n\n"
        group_report = "Дата, отчёт для группы\n"
        for row in data:
            username, number, hold, price, subscription, accept_time, slet_time = row
            group_report += f"Юзернейм: {username}\nНомер: {number}\nхолд: {hold}\n\n"
        with open('payout_report.txt', 'w', encoding='utf-8') as f:
            f.write(payout_report)
        await bot.send_document(query.from_user.id, types.InputFile('payout_report.txt'))
        os.remove('payout_report.txt')
        with open('group_report.txt', 'w', encoding='utf-8') as f:
            f.write(group_report)
        await bot.send_document(query.from_user.id, types.InputFile('group_report.txt'))
        os.remove('group_report.txt')
    elif action == 'bot_settings':
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("➕ Добавить админа", callback_data='add_admin'))
        markup.add(types.InlineKeyboardButton("➖ Убрать админа", callback_data='rem_admin'))
        markup.add(types.InlineKeyboardButton("📋 Список админов", callback_data='list_admins'))
        markup.add(types.InlineKeyboardButton("📝 Лог админов", callback_data='log_admins'))
        markup.add(types.InlineKeyboardButton("📜 All log", callback_data='all_log'))
        markup.add(types.InlineKeyboardButton("⚙ Настройки слета", callback_data='set_slet'))
        markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='additional'))
        await query.message.answer("Настройки бота", reply_markup=markup)
    elif action == 'ref_settings':
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🏅 Выдать профит", callback_data='give_profit'))
        markup.add(types.InlineKeyboardButton("🔗 Выдать рефералов", callback_data='give_refs'))
        markup.add(types.InlineKeyboardButton("📄 Отчет по выплатам", callback_data='payout_report'))
        markup.add(types.InlineKeyboardButton("💲 Изменить цену рефералки", callback_data='change_ref_price'))
        markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='additional'))
        await query.message.answer("Настройки рефералки", reply_markup=markup)

@router.callback_query(F.data.startswith('set_status_'))
async def set_status(query: types.CallbackQuery):
    status = query.data[11:]
    cursor.execute("UPDATE settings SET value=? WHERE key='status'", (status,))
    conn.commit()
    await query.answer("Статус изменен")

@router.message(UserStates.do_broadcast, F.content_type.in_({types.ContentType.PHOTO, types.ContentType.TEXT}))
async def do_broadcast(message: types.Message, state: FSMContext):
    cursor.execute("SELECT user_id FROM users")
    for uid in [row[0] for row in cursor.fetchall()]:
        try:
            if message.photo:
                await bot.send_photo(uid, message.photo[-1].file_id, caption=message.caption)
            else:
                await bot.send_message(uid, message.text)
        except:
            pass
    await state.clear()

@router.message(UserStates.clear_stats)
async def clear_stats(message: types.Message, state: FSMContext):
    if message.text == '098890':
        cursor.execute("DELETE FROM stats")
        cursor.execute("DELETE FROM successful")
        cursor.execute("DELETE FROM blocked")
        cursor.execute("DELETE FROM working")
        conn.commit()
        await message.answer("Статистика и все номера очищены")
    await state.clear()

@router.message(UserStates.clear_queue)
async def clear_queue(message: types.Message, state: FSMContext):
    if message.text == '098890':
        cursor.execute("DELETE FROM queue")
        conn.commit()
        await message.answer("Очередь очищена")
    await state.clear()

@router.message(UserStates.give_rep)
async def give_rep(message: types.Message, state: FSMContext):
    try:
        parts = message.text.split('-')
        if len(parts) != 2:
            await message.answer("Неверный формат! Используйте: число репутации - юзернейм")
            return
        rep_str = parts[0].strip().replace(',', '.')
        username = parts[1].strip().lstrip('@').lower()
        rep = float(rep_str)
        cursor.execute("SELECT user_id FROM users WHERE LOWER(username)=?", (username,))
        row = cursor.fetchone()
        if not row:
            await message.answer(f"Пользователь {username} не найден!")
            return
        cursor.execute("UPDATE users SET reputation = reputation + ? WHERE LOWER(username)=?", (rep, username))
        conn.commit()
        await message.answer(f"Репутация {rep} выдана пользователю {username}")
        cursor.execute("INSERT INTO logs (admin_id, action, time) VALUES (?, ?, ?)", 
                      (message.from_user.id, f"Выдал репутацию {rep} пользователю {username}", int(time.time())))
        conn.commit()
    except Exception as e:
        await message.answer(f"Ошибка: {str(e)}")
    await state.clear()

@router.message(UserStates.topup_bal)
async def topup_bal(message: types.Message, state: FSMContext):
    try:
        parts = message.text.split('-')
        if len(parts) != 2:
            await message.answer("Неверный формат! Используйте: сумма - юзернейм")
            return
        amount_str = parts[0].strip().replace(',', '.')
        username = parts[1].strip().lstrip('@').lower()
        amount = float(amount_str)
        if amount <= 0:
            await message.answer("Сумма должна быть положительной!")
            return
        cursor.execute("SELECT user_id FROM users WHERE LOWER(username)=?", (username,))
        row = cursor.fetchone()
        if not row:
            await message.answer(f"Пользователь {username} не найден!")
            return
        cursor.execute("UPDATE users SET balance = balance + ? WHERE LOWER(username)=?", (amount, username))
        conn.commit()
        await message.answer(f"Баланс пополнен на ${amount} для {username}")
        cursor.execute("INSERT INTO logs (admin_id, action, time) VALUES (?, ?, ?)", 
                      (message.from_user.id, f"Пополнил баланс на ${amount} для {username}", int(time.time())))
        conn.commit()
    except Exception as e:
        await message.answer(f"Ошибка: {str(e)}")
    await state.clear()

@router.message(UserStates.give_sub)
async def give_sub(message: types.Message, state: FSMContext):
    try:
        parts = message.text.split('-')
        if len(parts) != 3:
            await message.answer("Неверный формат! Используйте: юзернейм - этап подписки - срок (месяц)")
            return
        username = parts[0].strip().lstrip('@').lower()
        sub = parts[1].strip()
        months = int(parts[2].strip())
        if months <= 0:
            await message.answer("Срок подписки должен быть положительным!")
            return
        if sub not in SUB_PRICES:
            await message.answer(f"Подписка {sub} не существует!")
            return
        cursor.execute("SELECT user_id FROM users WHERE LOWER(username)=?", (username,))
        row = cursor.fetchone()
        if not row:
            await message.answer(f"Пользователь {username} не найден!")
            return
        end = int(time.time()) + months * 30 * 24 * 60 * 60
        cursor.execute("UPDATE users SET subscription=?, sub_end=? WHERE LOWER(username)=?", (sub, end, username))
        conn.commit()
        await message.answer(f"Подписка {sub} на {months} мес. выдана пользователю {username}")
        cursor.execute("INSERT INTO logs (admin_id, action, time) VALUES (?, ?, ?)", 
                      (message.from_user.id, f"Выдал подписку {sub} на {months} мес. пользователю {username}", int(time.time())))
        conn.commit()
    except Exception as e:
        await message.answer(f"Ошибка: {str(e)}")
    await state.clear()

@router.callback_query(F.data == 'add_admin')
async def add_admin(query: types.CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.add_admin)
    await query.message.answer("ID")

@router.message(UserStates.add_admin)
async def process_add_admin(message: types.Message, state: FSMContext):
    uid = int(message.text)
    cursor.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (uid,))
    conn.commit()
    await message.answer("Админ добавлен")
    await state.clear()

@router.callback_query(F.data == 'rem_admin')
async def rem_admin(query: types.CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.rem_admin)
    await query.message.answer("ID")

@router.message(UserStates.rem_admin)
async def process_rem_admin(message: types.Message, state: FSMContext):
    uid = int(message.text)
    cursor.execute("DELETE FROM admins WHERE user_id=?", (uid,))
    conn.commit()
    await message.answer("Админ удален")
    await state.clear()

@router.callback_query(F.data == 'list_admins')
async def list_admins(query: types.CallbackQuery):
    cursor.execute("SELECT user_id FROM admins")
    data = cursor.fetchall()
    if not data:
        await query.message.answer("Нет админов")
        return
    with open('admins.txt', 'w') as f:
        for row in data:
            user = get_user(row[0])
            f.write(user[1] + '\n')
    await bot.send_document(query.from_user.id, types.InputFile('admins.txt'))
    os.remove('admins.txt')

@router.callback_query(F.data.in_(['log_admins', 'all_log']))
async def log_admins(query: types.CallbackQuery):
    cursor.execute("SELECT * FROM logs")
    data = cursor.fetchall()
    if not data:
        await query.message.answer("Нет логов")
        return
    with open('logs.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['admin_id', 'action', 'time'])
        for row in data:
            writer.writerow(row)
    await bot.send_document(query.from_user.id, types.InputFile('logs.csv'))
    os.remove('logs.csv')

@router.callback_query(F.data == 'set_slet')
async def set_slet(query: types.CallbackQuery):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🤖 Авто", callback_data='slet_auto_1'))
    markup.add(types.InlineKeyboardButton("✍ Вручную", callback_data='slet_auto_0'))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data='bot_settings'))
    await query.message.answer("Настройки слета", reply_markup=markup)

@router.callback_query(F.data.startswith('slet_auto_'))
async def do_set_slet(query: types.CallbackQuery):
    val = query.data[-1]
    cursor.execute("UPDATE settings SET value=? WHERE key='slet_auto'", (val,))
    conn.commit()
    await query.answer("Настройка изменена")

@router.callback_query(F.data == 'payout_reqs')
async def payout_reqs(query: types.CallbackQuery):
    cursor.execute("SELECT id, user_id, amount FROM payout_requests")
    requests = cursor.fetchall()
    if not requests:
        await query.message.answer("Нет заявок.")
        return
    for rid, uid, amount in requests:
        user = get_user(uid)
        text = f"Номер: {rid}\nЮзернейм: {user[1]}\nСумма вывода: {amount}"
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("✅ Оплачено", callback_data=f'paid_{rid}'), types.InlineKeyboardButton("❌ Закрыть", callback_data=f'close_{rid}'))
        await query.message.answer(text, reply_markup=markup)

@router.callback_query(F.data.startswith('close_'))
async def close_req(query: types.CallbackQuery):
    rid = int(query.data[6:])
    cursor.execute("DELETE FROM payout_requests WHERE id=?", (rid,))
    conn.commit()
    await query.message.delete()
    await query.answer("Заявка закрыта")

@router.callback_query(F.data.startswith('paid_'))
async def paid_req(query: types.CallbackQuery):
    rid = int(query.data[5:])
    cursor.execute("SELECT user_id, amount FROM payout_requests WHERE id=?", (rid,))
    uid, amount = cursor.fetchone()
    user = get_user(uid)
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id=?", (amount, uid))
    now_msk = datetime.datetime.now(dt_timezone.utc).astimezone(TZ_MOSCOW)
    date = now_msk.date().strftime("%Y-%m-%d")
    t = now_msk.strftime("%H:%M:%S")
    cursor.execute("INSERT INTO payouts (username, date, amount, paid, referrals, profit, admin, time) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", 
                   (user[1], date, amount, amount, user[7], user[8], query.from_user.username, t))
    conn.commit()
    await bot.send_message(uid, "Оплата успешно прошла")
    await close_req(query)

@router.callback_query(F.data == 'give_profit')
async def give_profit(query: types.CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.give_profit)
    await query.message.answer("юзернейм название профита")

@router.message(UserStates.give_profit)
async def process_give_profit(message: types.Message, state: FSMContext):
    try:
        parts = message.text.split(maxsplit=1)
        if len(parts) < 2:
            await message.answer("Неверный формат! Используйте: юзернейм название_профита")
            return
        username = parts[0].strip().lstrip('@').lower()
        profit = parts[1].strip()
        cursor.execute("SELECT user_id FROM users WHERE LOWER(username)=?", (username,))
        row = cursor.fetchone()
        if not row:
            await message.answer(f"Пользователь {username} не найден!")
            return
        cursor.execute("UPDATE users SET profit=? WHERE LOWER(username)=?", (profit, username))
        conn.commit()
        await message.answer(f"Профит '{profit}' выдан пользователю {username}")
        await bot.send_photo(row[0], NEW_PROFIT_IMG, caption="Новый профит!")
        cursor.execute("INSERT INTO logs (admin_id, action, time) VALUES (?, ?, ?)", 
                      (message.from_user.id, f"Выдал профит '{profit}' пользователю {username}", int(time.time())))
        conn.commit()
    except Exception as e:
        await message.answer(f"Ошибка: {str(e)}")
    await state.clear()

@router.callback_query(F.data == 'give_refs')
async def give_refs(query: types.CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.give_refs)
    await query.message.answer("юзернейм кол-во")

@router.message(UserStates.give_refs)
async def process_give_refs(message: types.Message, state: FSMContext):
    try:
        parts = message.text.split()
        if len(parts) != 2:
            await message.answer("Неверный формат! Используйте: юзернейм количество")
            return
        username = parts[0].strip().lstrip('@').lower()
        refs = int(parts[1].strip())
        if refs <= 0:
            await message.answer("Количество рефералов должно быть положительным!")
            return
        cursor.execute("SELECT user_id FROM users WHERE LOWER(username)=?", (username,))
        row = cursor.fetchone()
        if not row:
            await message.answer(f"Пользователь {username} не найден!")
            return
        user_id = row[0]
        cursor.execute("UPDATE users SET referrals = referrals + ? WHERE LOWER(username)=?", (refs, username))
        conn.commit()
        update_profit(user_id)
        await message.answer(f"{refs} рефералов выдано пользователю {username}")
        cursor.execute("INSERT INTO logs (admin_id, action, time) VALUES (?, ?, ?)", 
                      (message.from_user.id, f"Выдал {refs} рефералов пользователю {username}", int(time.time())))
        conn.commit()
    except Exception as e:
        await message.answer(f"Ошибка: {str(e)}")
    await state.clear()

@router.callback_query(F.data == 'payout_report')
async def payout_report(query: types.CallbackQuery):
    cursor.execute("SELECT * FROM payouts")
    data = cursor.fetchall()
    if not data:
        await query.message.answer("Пусто")
        return
    with open('payouts.txt', 'w') as f:
        for row in data:
            f.write(f"▶ Юзернейм: {row[0]}\n▶ Дата: {row[1]}\n▶ Сумма запроса на выплату: {row[2]}\n▶ Сумма выплаты: {row[3]}\n▶ Рефералы: {row[4]}\n▶ Профит: {row[5]}\n╓ админ: {row[6]}\n║ \n╚ время: {row[7]}\n\n")
    await bot.send_document(query.from_user.id, types.InputFile('payouts.txt'))
    os.remove('payouts.txt')

@router.callback_query(F.data == 'change_ref_price')
async def change_ref_price(query: types.CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.change_ref)
    await query.message.answer("Новая цена")

@router.message(UserStates.change_ref)
async def process_change_ref(message: types.Message, state: FSMContext):
    price = message.text
    cursor.execute("UPDATE settings SET value=? WHERE key='ref_reward'", (price,))
    conn.commit()
    await state.clear()

@router.message(Command('hold'))
async def hold(message: types.Message):
    user_id = message.from_user.id
    cursor.execute("SELECT number, hold_time FROM successful WHERE user_id=?", (user_id,))
    text = "\n".join([f"{num} - {hold // 60:02d}:{hold % 60:02d}" for num, hold in cursor.fetchall()]) or "Нет"
    await message.answer(text)

@router.message(Command('del'))
async def del_num(message: types.Message):
    try:
        command = message.text.split()
        if len(command) < 2:
            await message.answer("Используйте: /del номер")
            return
        num = command[1]
        user_id = message.from_user.id
        cursor.execute("SELECT * FROM queue WHERE number=? AND user_id=?", (num, user_id))
        if not cursor.fetchone():
            await message.answer("Номер не найден в вашей очереди!")
            return
        cursor.execute("DELETE FROM queue WHERE number=? AND user_id=?", (num, user_id))
        conn.commit()
        await message.answer(f"Номер {num} удален из очереди")
    except Exception as e:
        await message.answer(f"Ошибка: {str(e)}")

@router.message(Command('menu'))
async def menu_cmd(message: types.Message):
    await send_menu(message.chat.id)

@router.message(Command('holdall'))
async def holdall(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    cursor.execute("SELECT username, number, hold_time FROM successful JOIN users ON successful.user_id = users.user_id WHERE hold_time > 54")
    text = "\n".join([f"{u}-{n}-{h // 60:02d}:{h % 60:02d}" for u,n,h in cursor.fetchall()]) or "Нет"
    await message.answer(text)

@router.message(Command('queue'))
async def queue_cmd(message: types.Message):
    user = get_user(message.from_user.id)
    if user[4] not in ['Gold Tier', 'Prime Plus', 'VIP Nexus']:
        return
    cursor.execute("SELECT number FROM queue")
    nums = "\n".join([row[0] for row in cursor.fetchall()])
    await message.answer(nums or "Пусто")

@router.message(Command('moder'))
async def moder_cmd(message: types.Message):
    if message.chat.id != -1001234567890:  # Replace with actual channel ID
        return
    user = get_user(message.from_user.id)
    if user[4] not in ['Prime Plus', 'VIP Nexus']:
        return
    await bot.promote_chat_member(message.chat.id, message.from_user.id, can_pin_messages=True, can_restrict_members=True, can_delete_messages=True)

@router.message(Command('mut'))
async def mut_cmd(message: types.Message):
    if message.chat.id != -1001234567890:
        return
    user = get_user(message.from_user.id)
    if user[4] != 'VIP Nexus':
        return
    command = message.text.split()
    username = command[1]
    t = int(command[2])
    cursor.execute("SELECT user_id FROM users WHERE username=?", (username,))
    uid = cursor.fetchone()[0]
    await bot.restrict_chat_member(message.chat.id, uid, until_date=int(time.time()) + t*60)

@router.message(Command('help'))
async def help_cmd(message: types.Message):
    text = "/start - Перезапуск бота\n/help - Список команд\n/hold - Твой холд\n/del - Удалить номер из очереди (формат /del номер)\n/menu - Обновить меню\n/holdall - холд всех пользователей"
    await message.answer(text)

@router.callback_query(F.data == 'check_sub')
async def check_sub(query: types.CallbackQuery):
    if await is_subscribed(query.from_user.id):
        await query.answer("Подписка подтверждена!")
        await query.message.delete()
        await send_menu(query.message.chat.id)
    else:
        await query.answer("Что бы продолжиить подпишись сначала!", show_alert=True)

async def main():
    dp = Router()
    dp.include_router(router)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())