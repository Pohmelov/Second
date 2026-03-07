import os
import logging
import random
import json
import requests
from datetime import datetime, timedelta, timezone, time
from telegram import ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.ext import JobQueue

BOT_TOKEN = os.getenv('BOT_TOKEN')

# Настройки
ANNIVERSARY_DATE = datetime(2026, 10, 26)
START_DATE = datetime(2024, 10, 26)
TIMEZONE_OFFSET = 3

# Файл для сохранения chat_id
CHAT_IDS_FILE = "chat_ids.json"

def load_chat_ids():
    """Загружает chat_id из файла"""
    try:
        if os.path.exists(CHAT_IDS_FILE):
            with open(CHAT_IDS_FILE, 'r') as f:
                data = json.load(f)
                return set(data)
        return set()
    except Exception as e:
        logger.error(f"Ошибка загрузки chat_ids: {e}")
        return set()

def save_chat_ids():
    """Сохраняет chat_id в файл"""
    try:
        with open(CHAT_IDS_FILE, 'w') as f:
            json.dump(list(CHAT_IDS), f)
    except Exception as e:
        logger.error(f"Ошибка сохранения chat_ids: {e}")

CHAT_IDS = load_chat_ids()

# Любовные сообщения
LOVE_MESSAGES = [
    "Я тебя очень люблю, зай))💕",
    "Ты самая лучшая девушка на свете))🌟❤️",
    "Каждый день с тобой - это счастье))💕",
    "Спасибо, что ты есть у меня, малыш❤️",
    "Я постоянно думаю о тебе, миленькая моя))💭💕",
    "Ты мой мир, моя вселенная, мое все))❤️",
    "Любви тебе, моя принцесса)👑💕",
    "Обнимаю тебя крепко-крепко и не отпускаю))💕",
    "Целую и обнимаю)\nмуа муа муа))❤️",
    "Просто хотел напомнить, что ты лучшая💗",
    "Ты в моих мыслях. Как всегда))❤️", 
    "Ты — причина моей улыбки))💕",
    "Я безумно по тебе скучаю, милая моя)",
    "Ты вдохновляешь меня становиться лучше каждый день.",
    "Как же мне повезло в жизни найти тебя))❤️",
    "Мне не хватает твоего тепла рядом..",
    "Любовь к тебе — это не чувство, а мое новое состояние души❤️",
    "Моя любовь к тебе не имеет границ, начала и конца❤️",
    "Ты мое самое дорогое сокровище))💕",
    "Очень надеюсь, что при встрече не ослепну от твоей красоты))❤️",
    "Ты слаще любого Nuts))❤️"
]

# Причины любви (новая функция)
LOVE_REASONS = [
    "за твою улыбку, от которой у меня бабочки в животе)) 💕",
    "за то, как ты смешно морщишь носик, когда смеешься)) ❤️",
    "за твою доброту и заботу)) 🌸",
    "за то, что ты всегда меня поддерживаешь)) 🌟",
    "за твой заразительный смех)) 🎵",
    "за то, как вкусно пахнут твои волосы)) 💫",
    "за твои нежные объятия)) 🫂",
    "за то, что ты веришь в меня)) 💪",
    "за твои смешные фотки с котиками)) 🐱",
    "за то, что ты просто есть в моей жизни)) ✨"
]

# Смешные фразы (новая функция)
FUNNY_PHRASES = [
    "🚂 Ту-тууууу... Это паровозик любви прибыл на станцию 'Твое сердечко'!",
    "🐱 Мяу? То есть, я тебя люблю))",
    "🎪 Фокус-покус... Ты стала еще красивее! (как такое возможно?)",
    "🐝 Ж-ж-ж-ж... Это пчелка любви прилетела сказать, что ты медовенькая)",
    "🦊 Я тут лисичкой подкрался, чтобы сказать 'люблю'!",
    "🐧 Пингвин передает привет из Антарктиды и говорит, что ты теплая)",
    "🦒 Жираф бы точно оценил твою шею... шучу, ты прекрасна целиком!",
    "🐼 Панда одобряет твой выбор бамбука... то есть меня)",
]

# Праздники
HOLIDAYS = {
    "🎄 Новый Год": {
        "date": datetime(2026, 1, 1),
        "day_before_message": "🎄 До Нового Года остался всего 1 день!! Готовь бенгальские огоньки))✨",
        "day_of_message": "🎉🎄 C Новым Годом, миленькая моя девочка!))🎊\nПусть этот год принесет нам много счастливых моментов вместе!) Я тебя очень люблю))💕"
    },
    "⭐ Рождество": {
        "date": datetime(2026, 1, 7),
        "day_before_message": "⭐ Завтра Рождество, котеночек)",
        "day_of_message": "⭐ С Рождеством Христовым, моя хорошая! Пусть в твоей жизни будет много света и пусть ангел-хранитель оберегает тебя))⭐"
    },
    "💗 14 февраля": {
        "date": datetime(2026, 2, 14),
        "day_before_message": "Завтра день всех влюбленных, малыш))💗",
        "day_of_message": "💗 Заай)) Любовь моя)) Это тоже наш день)) Я тебя очен люблю))💗"
    },    
    "🛡️ 23 февраля": {
        "date": datetime(2026, 2, 23),
        "day_before_message": "Бегом в магазин за камуфляжными носочками)",  # Без уведомления
        "day_of_message": "УиииИиИии, поздравь всех твоих родных и настоящих защитников Отечества)"      # Без уведомления
    },
    "🌺 8 Марта": {
        "date": datetime(2026, 3, 8),
        "day_before_message": "🌺 Завтра 8 Марта) Готовься к комплиментам, моя прекрасная))",
        "day_of_message": "🌺 С 8 Марта, самая красивая и нежная девушка на свете!)) Ты - мое весеннее солнышко!))💐"
    },
    "🎉 🎂 Твой День Рождения": {
        "date": datetime(2026, 3, 18),
        "day_before_message": "🎂 Завтра твой День Рождения!! Готовься к самому лучшему дню в году!)",
        "day_of_message": "🎉 Солнышко мое любимое)) С днем рождения тебя!!)) 🎊\nЖелаю тебе всего самого прекрасного, малыш)) Ты заслуживаешь весь мир!))\nЯ тебя безумно сильно люблю!))💝"
    },
    "🍮 🐣 Пасха": {
        "date": datetime(2026, 4, 12),
        "day_before_message": "🐣 Завтра Пасха! Готовимся к светлому празднику))",
        "day_of_message": "🍮 Христос Воскрес, моя хорошая!) Пусть в твоей жизни всегда будет вера, надежда и любовь))💝"
    },
    "🎉 🎂 Мой День Рождения": {
        "date": datetime(2026, 5, 12),
        "day_before_message": "У кого-то днюшка скоро? Не знаю, я не в курсе",  # Без уведомления
        "day_of_message": "УИУИУИУУИУИУ"      # Без уведомления
    },
    "☀️ Первый день лета": {
        "date": datetime(2026, 6, 1),
        "day_before_message": "☀️ Завтра первый день лета))",
        "day_of_message": "☀️ С первым днем лета, мое солнышко!))\nПусть это лето будет самым теплым и счастливым для нас))🌞"
    },
    "❤️ Наша годовщина": {
        "date": datetime(2026, 10, 26),
        "day_before_message": "💝 Завтра наша годовщина!! Я так тебя люблю и жду этот день!)",
        "day_of_message": "🎉 С НАШЕЙ ГОДОВЩИНОЮ, МОЯ ЛЮБИМАЯ!!! 💕\nЭто самый счастливый день в моей жизни! Спасибо, что ты со мной!\nЯ тебя безумно люблю, малышечка моя, Нинуличка))💖"
    },
}

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# === ФУНКЦИЯ ПОГОДЫ (Open-Meteo, без API-ключа) ===
def get_weather(city="Moscow"):
    """
    Получает погоду для указанного города через Open-Meteo API
    Возвращает словарь с данными или None при ошибке
    """
    try:
        # Сначала получаем координаты города
        geocoding_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=ru"
        geo_response = requests.get(geocoding_url, timeout=10)
        geo_data = geo_response.json()
        
        if not geo_data.get("results"):
            return None, "Город не найден 🙁"
        
        lat = geo_data["results"][0]["latitude"]
        lon = geo_data["results"][0]["longitude"]
        city_name = geo_data["results"][0]["name"]
        
        # Получаем погоду по координатам
        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true&timezone=auto"
        weather_response = requests.get(weather_url, timeout=10)
        weather_data = weather_response.json()
        
        if "current_weather" not in weather_data:
            return None, "Не удалось получить погоду 🙁"
        
        current = weather_data["current_weather"]
        temp = current["temperature"]
        wind = current["windspeed"]
        weather_code = current["weathercode"]
        
        # Коды погоды WMO и их описание
        weather_conditions = {
            0: ("☀️ Ясно", "☀️"),
            1: ("🌤 Главным образом ясно", "🌤"),
            2: ("⛅ Переменная облачность", "⛅"),
            3: ("☁️ Пасмурно", "☁️"),
            45: ("🌫 Туман", "🌫"),
            48: ("🌫 Туман с изморозью", "🌫"),
            51: ("🌧 Легкая морось", "🌧"),
            53: ("🌧 Морось", "🌧"),
            55: ("🌧 Сильная морось", "🌧"),
            56: ("🌧 Ледяная морось", "🌧"),
            57: ("🌧 Сильная ледяная морось", "🌧"),
            61: ("🌧 Небольшой дождь", "🌧"),
            63: ("🌧 Дождь", "🌧"),
            65: ("🌧 Сильный дождь", "🌧"),
            66: ("🌧 Ледяной дождь", "🌧"),
            67: ("🌧 Сильный ледяной дождь", "🌧"),
            71: ("🌨 Небольшой снег", "🌨"),
            73: ("🌨 Снег", "🌨"),
            75: ("🌨 Сильный снег", "🌨"),
            77: ("🌨 Снежная крупа", "🌨"),
            80: ("🌧 Ливень", "🌧"),
            81: ("🌧 Сильный ливень", "🌧"),
            82: ("🌧 Шквалистый ливень", "🌧"),
            85: ("🌨 Снегопад", "🌨"),
            86: ("🌨 Сильный снегопад", "🌨"),
            95: ("⛈ Гроза", "⛈"),
            96: ("⛈ Гроза с градом", "⛈"),
            99: ("⛈ Сильная гроза с градом", "⛈"),
        }
        
        weather_desc, weather_emoji = weather_conditions.get(weather_code, ("🌡 Особая погода", "🌡"))
        
        return {
            "city": city_name,
            "temp": temp,
            "wind": wind,
            "desc": weather_desc,
            "emoji": weather_emoji
        }, None
        
    except requests.exceptions.Timeout:
        return None, "Время ожидания истекло. Попробуй позже 🙁"
    except requests.exceptions.RequestException as e:
        return None, f"Ошибка соединения: {str(e)}"
    except Exception as e:
        return None, f"Ошибка: {str(e)}"

def get_weather_by_coords(lat, lon):
    """
    Получает погоду по координатам
    """
    try:
        # Получаем погоду по координатам
        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true&timezone=auto"
        weather_response = requests.get(weather_url, timeout=10)
        weather_data = weather_response.json()
        
        if "current_weather" not in weather_data:
            return None, "Не удалось получить погоду 🙁"
        
        # Получаем название города (обратное геокодирование)
        geo_url = f"https://geocoding-api.open-meteo.com/v1/reverse?latitude={lat}&longitude={lon}&language=ru"
        geo_response = requests.get(geo_url, timeout=10)
        geo_data = geo_response.json()
        
        city = "твоем месте"
        if geo_data.get("results"):
            city = geo_data["results"][0]["name"]
        
        current = weather_data["current_weather"]
        temp = current["temperature"]
        wind = current["windspeed"]
        weather_code = current["weathercode"]
        
        weather_conditions = {
            0: ("☀️ Ясно", "☀️"),
            1: ("🌤 Главным образом ясно", "🌤"),
            2: ("⛅ Переменная облачность", "⛅"),
            3: ("☁️ Пасмурно", "☁️"),
            45: ("🌫 Туман", "🌫"),
            48: ("🌫 Туман с изморозью", "🌫"),
            51: ("🌧 Легкая морось", "🌧"),
            61: ("🌧 Дождь", "🌧"),
            80: ("🌧 Ливень", "🌧"),
            95: ("⛈ Гроза", "⛈"),
        }
        
        weather_desc, weather_emoji = weather_conditions.get(weather_code, ("🌡 Особая погода", "🌡"))
        
        return {
            "city": city,
            "temp": temp,
            "wind": wind,
            "desc": weather_desc,
            "emoji": weather_emoji
        }, None
        
    except Exception as e:
        return None, f"Ошибка: {str(e)}"

def get_correct_form(number, forms):
    """Возвращает правильную форму слова для числа"""
    if number % 10 == 1 and number % 100 != 11:
        return forms[0]
    elif 2 <= number % 10 <= 4 and (number % 100 < 10 or number % 100 >= 20):
        return forms[1]
    else:
        return forms[2]

def create_main_keyboard():
    """Создает нижнее меню с основными командами"""
    keyboard = [
        ["📅 До годовщины", "💝 Случайное сообщение"],
        ["🎉 До праздников", "📊 Дней вместе"],
        ["🌤 Погода", "💌 Почему люблю"],
        ["🎪 Смешинка"]  # Новая кнопка
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def create_weather_keyboard():
    """Клавиатура для запроса погоды"""
    keyboard = [
        [KeyboardButton("📍 Отправить геолокацию", request_location=True)],
        ["◀️ Назад в меню"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_days_until_anniversary():
    """Вычисляет сколько дней осталось до годовщины"""
    now_utc = datetime.now(timezone.utc)
    now_moscow = now_utc + timedelta(hours=TIMEZONE_OFFSET)
    current_date = now_moscow.date()
    
    next_anniversary = ANNIVERSARY_DATE.replace(year=current_date.year)
    if next_anniversary.date() < current_date:
        next_anniversary = next_anniversary.replace(year=current_date.year + 1)
    
    return (next_anniversary.date() - current_date).days

def get_days_together():
    """Вычисляет сколько дней мы уже вместе"""
    now_utc = datetime.now(timezone.utc)
    now_moscow = now_utc + timedelta(hours=TIMEZONE_OFFSET)
    current_date = now_moscow.date()
    
    days_together = (current_date - START_DATE.date()).days
    return days_together

def get_days_until_holiday(holiday_date):
    """Вычисляет сколько дней осталось до праздника"""
    now_utc = datetime.now(timezone.utc)
    now_moscow = now_utc + timedelta(hours=TIMEZONE_OFFSET)
    current_date = now_moscow.date()
    
    next_holiday = holiday_date.replace(year=current_date.year)
    if next_holiday.date() < current_date:
        next_holiday = next_holiday.replace(year=current_date.year + 1)
    
    return (next_holiday.date() - current_date).days

# === ОБРАБОТЧИКИ КОМАНД ===
async def start_command(update, context):
    """Обработчик команды /start"""
    user = update.effective_user
    chat_id = update.effective_chat.id
    
    CHAT_IDS.add(chat_id)
    save_chat_ids()
    
    days_together = get_days_together()
    
    welcome_text = f"""💕 Привет, моя любимая девочка))

Это наш ботик с разными прикольными штучками) 

📅 До годовщины - сколько дней до нашего дня
💝 Случайное сообщение - милая плюшка)
🎉 До праздников - сколько до них осталось
📊 Дней вместе - сколько дней мы уже вместе
🌤 Погода - узнать погоду в любом городе
💌 Почему люблю - случайная причина
🎪 Смешинка - поднять настроение

Я тебя очень-очень люблю)) Ты у меня самая прекрасная))💕

С любовью, твой Никитка))❤️"""

    await update.message.reply_text(
        welcome_text, 
        reply_markup=create_main_keyboard()
    )
    logger.info(f"Пользователь {user.id} запустил бота, chat_id: {chat_id}")

async def days_command(update, context):
    """Показывает сколько дней осталось до годовщины"""
    days_left = get_days_until_anniversary()
    days_form = get_correct_form(days_left, ['день', 'дня', 'дней'])
    
    if days_left == 0:
        message = "🎉 Малыш, с годовщиной)) 🎉\nСегодня наш особенный день) Люблю тебя больше всего на свете) Мы дождались)💕"
    elif days_left == 1:
        message = f"Завтра наша годовщина) Всего 1 {days_form} остался)❤️\nЯ так тебя люблю))"
    else:
        message = f"До нашей годовщины\nосталось {days_left} {days_form}))💕"
    
    await update.message.reply_text(message, reply_markup=create_main_keyboard())

async def love_command(update, context):
    """Отправляет случайное любовное сообщение"""
    love_message = random.choice(LOVE_MESSAGES)
    await update.message.reply_text(love_message, reply_markup=create_main_keyboard())

async def love_reason_command(update, context):
    """Отправляет случайную причину любви"""
    reason = random.choice(LOVE_REASONS)
    await update.message.reply_text(f"Я люблю тебя {reason}", reply_markup=create_main_keyboard())

async def funny_command(update, context):
    """Отправляет смешную фразу"""
    funny = random.choice(FUNNY_PHRASES)
    await update.message.reply_text(funny, reply_markup=create_main_keyboard())

async def holidays_command(update, context):
    """Показывает все ближайшие праздники"""
    holiday_text = "🎉 Сколько осталось до праздников:\n\n"
    
    sorted_holidays = sorted(
        [(name, data["date"]) for name, data in HOLIDAYS.items()],
        key=lambda x: get_days_until_holiday(x[1])
    )
    
    for holiday_name, holiday_date in sorted_holidays:
        days_left = get_days_until_holiday(holiday_date)
        days_form = get_correct_form(days_left, ['день', 'дня', 'дней'])
        
        if days_left == 0:
            holiday_text += f" {holiday_name} - СЕГОДНЯ!🎊\n"
        elif days_left == 1:
            holiday_text += f" {holiday_name} - завтра! ({holiday_date.strftime('%d.%m')})\n"
        else:
            holiday_text += f" {holiday_name} - через {days_left} {days_form} ({holiday_date.strftime('%d.%m')})\n"
    
    await update.message.reply_text(holiday_text, reply_markup=create_main_keyboard())

async def days_together_command(update, context):
    """Показывает сколько дней мы уже вместе"""
    days_together = get_days_together()
    days_form = get_correct_form(days_together, ['день', 'дня', 'дней'])
    
    if days_together == 365:
        message = f"Ровно {days_together} {days_form} мы вместе))❤️\nЭто был самый счастливый год в моей жизни)) Люблю тебя безумно)❤️❤️❤️"
    elif days_together > 365:
        years = days_together // 365
        remaining_days = days_together % 365
        years_form = get_correct_form(years, ['год', 'года', 'лет'])
        days_form_remaining = get_correct_form(remaining_days, ['день', 'дня', 'дней'])
        message = f"❤️ Уже {years} {years_form} и {remaining_days} {days_form_remaining} мы вместе)\n\nВсего {days_together} {days_form} счастья) И с каждым днем я люблю тебя все сильнее) 💕"
    else:
        message = f"💕 Мы вместе уже {days_together} {days_form})\n\nКаждый из них был наполнен твоей любовью и теплом) Я самый счастливый)💖"
    
    await update.message.reply_text(message, reply_markup=create_main_keyboard())

async def weather_command(update, context):
    """Запрашивает город для погоды"""
    await update.message.reply_text(
        "🌍 Напиши название города или отправь геолокацию:", 
        reply_markup=create_weather_keyboard()
    )
    context.user_data["waiting_for_city"] = True

async def handle_location(update, context):
    """Обрабатывает полученную геолокацию"""
    location = update.message.location
    lat = location.latitude
    lon = location.longitude
    
    await update.message.reply_text("🔍 Ищу погоду по твоему местоположению...")
    
    weather_data, error = get_weather_by_coords(lat, lon)
    
    if error:
        await update.message.reply_text(f"😕 {error}", reply_markup=create_main_keyboard())
    else:
        message = (f"{weather_data['emoji']} Погода в {weather_data['city']}:\n\n"
                  f"🌡 Температура: {weather_data['temp']}°C\n"
                  f"💨 Ветер: {weather_data['wind']} км/ч\n"
                  f"📋 Описание: {weather_data['desc']}\n\n"
                  f"☀️ Хорошего дня, любимая!")
        
        await update.message.reply_text(message, reply_markup=create_main_keyboard())
    
    context.user_data["waiting_for_city"] = False

async def handle_message(update, context):
    """Обработчик обычных сообщений"""
    user_text = update.message.text
    
    # Проверяем, ждем ли мы город для погоды
    if context.user_data.get("waiting_for_city"):
        if user_text == "◀️ Назад в меню":
            context.user_data["waiting_for_city"] = False
            await update.message.reply_text("Возвращаемся в меню 💕", reply_markup=create_main_keyboard())
            return
            
        city = user_text
        await update.message.reply_text(f"🔍 Ищу погоду в городе {city}...")
        
        weather_data, error = get_weather(city)
        
        if error:
            await update.message.reply_text(f"😕 {error}\nПопробуй другой город или нажми 'Назад'", 
                                          reply_markup=create_weather_keyboard())
        else:
            message = (f"{weather_data['emoji']} Погода в городе {weather_data['city']}:\n\n"
                      f"🌡 Температура: {weather_data['temp']}°C\n"
                      f"💨 Ветер: {weather_data['wind']} км/ч\n"
                      f"📋 Описание: {weather_data['desc']}\n\n"
                      f"☀️ Хорошего дня, любимая!")
            
            await update.message.reply_text(message, reply_markup=create_main_keyboard())
            context.user_data["waiting_for_city"] = False
        return
    
    # Обработка нажатий кнопок меню
    if user_text == "📅 До годовщины":
        await days_command(update, context)
    elif user_text == "💝 Случайное сообщение":
        await love_command(update, context)
    elif user_text == "🎉 До праздников":
        await holidays_command(update, context)
    elif user_text == "📊 Дней вместе":
        await days_together_command(update, context)
    elif user_text == "🌤 Погода":
        await weather_command(update, context)
    elif user_text == "💌 Почему люблю":
        await love_reason_command(update, context)
    elif user_text == "🎪 Смешинка":
        await funny_command(update, context)
    elif user_text == "◀️ Назад в меню":
        await update.message.reply_text("Возвращаемся в меню 💕", reply_markup=create_main_keyboard())
    elif any(word in user_text.lower() for word in ['привет', 'пивет', 'hi', 'здаров']):
        await update.message.reply_text("Привет, любимая)💕", reply_markup=create_main_keyboard())
    elif any(word in user_text.lower() for word in ['люблю', 'love', 'обожаю']):
        await update.message.reply_text("Я тебя тоже очень люблю))💕", reply_markup=create_main_keyboard())
    elif any(word in user_text.lower() for word in ['муаа', 'муа', 'целую']):
        await update.message.reply_text("Муа муа муаа муа муа муаа))💕", reply_markup=create_main_keyboard())
    elif any(word in user_text.lower() for word in ['скучаю', 'скучаешь', 'miss']):
        await update.message.reply_text("Я тоже очень по тебе скучаю) С нетерпением жду нашей встречи)) 💖", 
                                      reply_markup=create_main_keyboard())
    else:
        await update.message.reply_text(
            'Я тебя не совсем понял, солнышко) 💕\nИспользуй кнопки меню внизу или напиши "привет" ❤️', 
            reply_markup=create_main_keyboard()
        )

# === ЕЖЕДНЕВНЫЕ УВЕДОМЛЕНИЯ ===
async def send_daily_reminder(context: ContextTypes.DEFAULT_TYPE):
    """Ежедневное напоминание в 13:00 по Москве"""
    if not context.bot:
        logger.error("Bot not initialized in job context")
        return
        
    days_left = get_days_until_anniversary()
    days_together = get_days_together()
    days_left_form = get_correct_form(days_left, ['день', 'дня', 'дней'])
    days_together_form = get_correct_form(days_together, ['день', 'дня', 'дней'])
    
    if days_left == 0:
        message = "🎉 С годовщиной, мое солнышко)) 🎉\nСегодня наш особенный день)) Люблю тебя больше всего на свете))💕\nТы сделала меня самым счастливым человеком!"
    elif days_left == 1:
        message = f"Завтра наша годовщина, милая))\nВсего 1 {days_left_form} остался)\nЯ так тебя люблю))❤️"
    else:
        message = f"❤️ До нашей годовщины осталось {days_left} {days_left_form}))\nА сегодня у нас уже {days_together} {days_together_form} вместе))💕"
    
    for chat_id in CHAT_IDS.copy():
        try:
            await context.bot.send_message(chat_id=chat_id, text=message)
            logger.info(f"Ежедневное уведомление отправлено в chat_id: {chat_id}")
        except Exception as e:
            logger.error(f"Ошибка отправки в chat_id {chat_id}: {e}")
            CHAT_IDS.discard(chat_id)
            save_chat_ids()

async def send_holiday_reminders(context: ContextTypes.DEFAULT_TYPE):
    """Проверяет и отправляет уведомления о праздниках в 00:00 по Москве"""
    if not context.bot:
        logger.error("Bot not initialized in job context")
        return
        
    now_utc = datetime.now(timezone.utc)
    now_moscow = now_utc + timedelta(hours=TIMEZONE_OFFSET)
    current_date = now_moscow.date()
    
    for holiday_name, holiday_data in HOLIDAYS.items():
        holiday_date = holiday_data["date"]
        days_until_holiday = get_days_until_holiday(holiday_date)
        
        if days_until_holiday == 1 and holiday_data["day_before_message"]:
            message = holiday_data["day_before_message"]
            await send_message_to_all_chats(context, message, f"предпраздничное уведомление для {holiday_name}")
        
        elif days_until_holiday == 0 and holiday_data["day_of_message"]:
            message = holiday_data["day_of_message"]
            await send_message_to_all_chats(context, message, f"праздничное уведомление для {holiday_name}")

async def send_message_to_all_chats(context, message, log_description):
    """Вспомогательная функция для отправки сообщений во все чаты"""
    for chat_id in CHAT_IDS.copy():
        try:
            await context.bot.send_message(chat_id=chat_id, text=message)
            logger.info(f"{log_description} отправлено в chat_id: {chat_id}")
        except Exception as e:
            logger.error(f"Ошибка отправки {log_description} в chat_id {chat_id}: {e}")
            CHAT_IDS.discard(chat_id)
            save_chat_ids()

def main():
    """Основная функция"""
    if not BOT_TOKEN:
        logger.error("❌ BOT_TOKEN не найден! Убедитесь, что задана переменная окружения.")
        print("❌ ОШИБКА: BOT_TOKEN не найден!")
        print("💡 Решение: Добавьте переменную BOT_TOKEN в настройки Railway")
        return
    
    try:
        application = Application.builder().token(BOT_TOKEN).build()
        
        job_queue = application.job_queue
        
        if job_queue is None:
            logger.error("JobQueue не инициализирована!")
            print("❌ ОШИБКА: JobQueue не инициализирована!")
            print("💡 Решение: Убедитесь, что установлен пакет python-telegram-bot[job-queue]")
            return
        
        # Добавляем обработчики команд
        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(CommandHandler("days", days_command))
        application.add_handler(CommandHandler("love", love_command))
        application.add_handler(CommandHandler("holidays", holidays_command))
        application.add_handler(CommandHandler("together", days_together_command))
        application.add_handler(CommandHandler("weather", weather_command))
        application.add_handler(CommandHandler("reason", love_reason_command))
        application.add_handler(CommandHandler("funny", funny_command))
        
        # Обработчики сообщений
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        application.add_handler(MessageHandler(filters.LOCATION, handle_location))
        
        # Настраиваем ежедневные уведомления
        daily_time = time(hour=10, minute=0)  # 10:00 UTC = 13:00 МСК
        holiday_time = time(hour=21, minute=0)  # 21:00 UTC = 00:00 МСК
        
        job_queue.run_daily(
            send_daily_reminder,
            time=daily_time,
            days=tuple(range(7)),
            name="daily_reminder"
        )
        
        job_queue.run_daily(
            send_holiday_reminders,
            time=holiday_time,
            days=tuple(range(7)),
            name="holiday_reminders"
        )
        
        print("✅ Бот запущен с новыми функциями!")
        print("📅 Уведомления: 13:00 и 00:00 по Москве")
        print("🌤 Добавлена погода (Open-Meteo, без ключа)")
        print("💌 Добавлены причины любви")
        print("🎪 Добавлены смешинки")
        print("🚀 Бот готов к работе!")
        
        application.run_polling(allowed_updates=["message", "callback_query"])
        
    except Exception as e:
        logger.error(f"Ошибка при запуске бота: {e}")
        print(f"❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()






