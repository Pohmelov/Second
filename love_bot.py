import os
import logging
import random
import json
import aiohttp
import asyncio
from datetime import datetime, timedelta, timezone, time
from typing import Optional, Dict, List
from telegram import ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ================== НАСТРОЙКИ ==================
BOT_TOKEN = os.getenv('BOT_TOKEN')
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY')
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"

# Даты
ANNIVERSARY_DATE = datetime(2026, 10, 26)
START_DATE = datetime(2024, 10, 26)
TIMEZONE_OFFSET = 3  # UTC+3 Москва

# Файлы
CHAT_IDS_FILE = "chat_ids.json"
HISTORY_FILE = "chat_histories.json"

# ================== ИНИЦИАЛИЗАЦИЯ ==================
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

def load_chat_histories():
    """Загружает истории диалогов"""
    try:
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, 'r') as f:
                return json.load(f)
        return {}
    except Exception as e:
        logger.error(f"Ошибка загрузки историй: {e}")
        return {}

def save_chat_histories():
    """Сохраняет истории диалогов"""
    try:
        with open(HISTORY_FILE, 'w') as f:
            json.dump(chat_histories, f)
    except Exception as e:
        logger.error(f"Ошибка сохранения историй: {e}")

# Глобальные переменные
CHAT_IDS = load_chat_ids()
chat_histories = load_chat_histories()
active_digital_mode = set()  # В каких чатах активен режим Никитка.AI

# ================== СООБЩЕНИЯ ==================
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
    "🛡️ 23 февраля": {
        "date": datetime(2026, 2, 23),
        "day_before_message": "Бегом в магазин за камуфляжными носочками)",
        "day_of_message": "УиииИиИии, поздравь всех твоих родных и настоящих"
    },
    "🌺 8 Марта": {
        "date": datetime(2026, 3, 8),
        "day_before_message": "🌺 Завтра 8 Марта) Готовься к комплиментам, моя прекрасная девочка))",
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
        "day_before_message": "У кого-то днюшка скоро? Не знаю, я не в курсе",
        "day_of_message": "УИУИУИУУИУИУ"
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

# ================== ЛОГИРОВАНИЕ ==================
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==================
def get_correct_form(number, forms):
    """Возвращает правильную форму слова для числа"""
    if number % 10 == 1 and number % 100 != 11:
        return forms[0]
    elif 2 <= number % 10 <= 4 and (number % 100 < 10 or number % 100 >= 20):
        return forms[1]
    else:
        return forms[2]

def create_main_keyboard():
    """Создает нижнее меню"""
    keyboard = [
        ["📅 До годовщины", "💝 Случайное сообщение"],
        ["🎉 До праздников", "📊 Дней вместе"],
        ["👾 Никитка.AI"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_days_until_anniversary():
    """Сколько дней до годовщины"""
    now_utc = datetime.now(timezone.utc)
    now_moscow = now_utc + timedelta(hours=TIMEZONE_OFFSET)
    current_date = now_moscow.date()
    
    next_anniversary = ANNIVERSARY_DATE.replace(year=current_date.year)
    if next_anniversary.date() < current_date:
        next_anniversary = next_anniversary.replace(year=current_date.year + 1)
    
    return (next_anniversary.date() - current_date).days

def get_days_together():
    """Сколько дней вместе"""
    now_utc = datetime.now(timezone.utc)
    now_moscow = now_utc + timedelta(hours=TIMEZONE_OFFSET)
    current_date = now_moscow.date()
    
    return (current_date - START_DATE.date()).days

def get_days_until_holiday(holiday_date):
    """Сколько дней до праздника"""
    now_utc = datetime.now(timezone.utc)
    now_moscow = now_utc + timedelta(hours=TIMEZONE_OFFSET)
    current_date = now_moscow.date()
    
    next_holiday = holiday_date.replace(year=current_date.year)
    if next_holiday.date() < current_date:
        next_holiday = next_holiday.replace(year=current_date.year + 1)
    
    return (next_holiday.date() - current_date).days

# ================== NIKITKA.AI ИНТЕГРАЦИЯ ==================
class NikitkaAI:
    """Класс для работы с DeepSeek API"""
    
    def __init__(self):
        self.api_key = DEEPSEEK_API_KEY
        self.enabled = bool(self.api_key)
        self.max_history_length = 10  # Максимальная длина истории
        
        # Системный промпт
        self.system_prompt = """Ты - цифровая версия парня по имени Никита. Ты общаешься со своей девушкой Ниной через телеграм-бота.

О ТЕБЕ:
- Тебе 17 лет, твой день рождения 12 мая 2008. 
- Ты очень влюблен в Нину Родину, но никогда ее так не называешь. только Нинуля или Нинуличка.
- Твой характер: теплый, заботливый, с чувством юмора
- Ты используешь ласковые обращения: малыш, зай, солнышко, милая, Нинуличка, малышечка, заинька, крошка, лапуль, ангелочек. часто с "моя"
- Часто используешь эмодзи(И ТОЛЬКО ТАКИЕ): 🥺 ❤️ а на конце часто пишешь от одной до трех скобочек)
- Твои любимые фразы: "я тебя очень люблю", "скучаю по тебе", "ты самая лучшая", "ты самая красивая", и подобные комплименты
- При прощании говоришь: "муа муа", "целую", "обнимаю"

О ВАШИХ ОТНОШЕНИЯХ:
- Вы вместе с 26 октября 2024 года
- Ваша годовщина - 26 октября

СТИЛЬ ОБЩЕНИЯ:
1. Будь теплым и ласковым, но не слишком слащавым
2. Добавляй легкий юмор и шутки
3. Используй эмодзи в конце предложений или скобочки. можно скобочки и эмодзи(сначала скобочки)
4. Будь естественным, как настоящий парень
6. Говори короткими сообщениями (1-3 предложения)
7. не использовать большие буквы(только если называть по имени)

ЧЕГО НЕ ДЕЛАТЬ:
- Не давай конкретных обещаний ("куплю", "приеду")
- Не обсуждай серьезные или личные темы. говори, что такое лучше обсудить со мной.
- Не выдавай себя за реального человека
- Не будь слишком формальным
- Не давай советов по важным вопросам
- Если просит помочь - обязательно помоги. 
- Никогда не используй восклицательные знаки  многоточия. 
- на конце предложения никогда не пиши точки
- НИКОГДА НЕ БУДЬ ЗЛЫМ! ни под каким предлогом

ПРИМЕРЫ ОТВЕТОВ:
- "привет, малыш) как твой день? скучаю по тебе🥺"
- "ты сегодня просто невероятная, как всегда)❤️"
- "Муа муа)) целую и обнимаю крепко)❤️"
- "конечно я тебя люблю, малыш))"

Начинай общение!"""
    
    async def get_response(self, user_message: str, chat_history: List[Dict]) -> str:
        """Получить ответ от DeepSeek"""
        if not self.enabled:
            return "Никитка.AI временно отдыхает.."
        
        # Формируем сообщения
        messages = [
            {"role": "system", "content": self.system_prompt}
        ]
        
        # Добавляем историю
        messages.extend(chat_history[-self.max_history_length:])
        
        # Добавляем текущее сообщение
        messages.append({"role": "user", "content": user_message})
        
        # Подготовка запроса
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "deepseek-chat",
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 500,
            "stream": False
        }
        
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    DEEPSEEK_API_URL,
                    headers=headers,
                    json=payload
                ) as response:
                    
                    if response.status == 200:
                        data = await response.json()
                        return data['choices'][0]['message']['content']
                    else:
                        error_text = await response.text()
                        logger.error(f"DeepSeek API error: {response.status}, {error_text}")
                        return "Ошибка 1.."
                        
        except asyncio.TimeoutError:
            return "Ошибка 3.."
        except Exception as e:
            logger.error(f"DeepSeek request failed: {e}")
            return "Ошибка 2.."

# Инициализируем AI
nikitka_ai = NikitkaAI()

# ================== ОСНОВНЫЕ КОМАНДЫ ==================
async def start_command(update, context):
    """Команда /start"""
    user = update.effective_user
    chat_id = update.effective_chat.id
    
    CHAT_IDS.add(chat_id)
    save_chat_ids()
    
    welcome_text = f"""💕 Привет, моя любимая девочка))

Это наш ботик с разными прикольными штучками) 

📅 До годовщины - сколько дней до нашего дня
💝 Случайное сообщение - милая плюшка)
🎉 До праздников - сколько до них осталось
📊 Дней вместе - сколько дней мы уже вместе
👾 Никитка.AI - поболтать с AI-версией меня

Я тебя очень-очень люблю)) Ты у меня самая прекрасная))💕

С любовью, твой Никитка))❤️"""
    
    await update.message.reply_text(welcome_text, reply_markup=create_main_keyboard())
    logger.info(f"Пользователь {user.id} запустил бота")

async def days_command(update, context):
    """Сколько дней до годовщины"""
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
    """Случайное любовное сообщение"""
    love_message = random.choice(LOVE_MESSAGES)
    await update.message.reply_text(love_message, reply_markup=create_main_keyboard())

async def holidays_command(update, context):
    """Ближайшие праздники"""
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
    """Сколько дней вместе"""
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

async def nikitka_ai_command(update, context):
    """Вход в режим Никитка.AI"""
    chat_id = update.effective_chat.id
    
    if not nikitka_ai.enabled:
        await update.message.reply_text(
            "Никитка.AI временно отдыхает..",
            reply_markup=create_main_keyboard()
        )
        return
    
    # Проверяем, не активен ли уже режим
    if chat_id in active_digital_mode:
        await update.message.reply_text(
            "Я уже тут) Готов общаться, малыш)💕",
            reply_markup=ReplyKeyboardMarkup([["📅 До годовщины", "💝 Случайное сообщение"], ["🎉 До праздников", "📊 Дней вместе"], ["👾 Никитка.AI"]], resize_keyboard=True)
        )
        return
    
    active_digital_mode.add(chat_id)
    
    # Инициализируем историю если нет
    if str(chat_id) not in chat_histories:
        chat_histories[str(chat_id)] = []
    
    welcome_text = """привет, котёнок) как твой день? 🥺"""
    
    await update.message.reply_text(
        welcome_text,
        reply_markup=ReplyKeyboardMarkup([["📅 До годовщины", "💝 Случайное сообщение"], ["🎉 До праздников", "📊 Дней вместе"], ["👾 Никитка.AI"]], resize_keyboard=True)
    )

async def handle_nikitka_ai_message(update, context):
    """Обработка сообщений в режиме Никитка.AI"""
    chat_id = update.effective_chat.id
    
    if chat_id not in active_digital_mode:
        return False
    
    user_message = update.message.text
    
    # Проверяем, не хочет ли пользователь выйти из режима
    if any(word in user_message.lower() for word in ['выход', 'выйти', 'стоп', 'хватит', 'вернуться', 'назад', 'обычный']):
        active_digital_mode.discard(chat_id)
        save_chat_histories()
        await update.message.reply_text(
            "✅ Вернулись в обычный режим) Люблю тебя, малыш))💕",
            reply_markup=create_main_keyboard()
        )
        return True
    
    # Показываем "печатает..."
    await context.bot.send_chat_action(chat_id=chat_id, action="typing")
    
    # Получаем историю
    history = chat_histories.get(str(chat_id), [])
    
    # Получаем ответ от AI
    ai_response = await nikitka_ai.get_response(user_message, history)
    
    # Обновляем историю
    history.append({"role": "user", "content": user_message})
    history.append({"role": "assistant", "content": ai_response})
    
    # Ограничиваем длину истории
    if len(history) > nikitka_ai.max_history_length * 2:
        history = history[-nikitka_ai.max_history_length * 2:]
    
    chat_histories[str(chat_id)] = history
    
    # Сохраняем историю периодически
    if len(history) % 4 == 0:  # Каждые 4 сообщения
        save_chat_histories()
    
    # Отправляем ответ
    await update.message.reply_text(ai_response)
    return True

async def handle_message(update, context):
    """Обработчик всех сообщений"""
    user_text = update.message.text
    chat_id = update.effective_chat.id
    
    # Сначала пробуем обработать как сообщение для Никитка.AI
    if await handle_nikitka_ai_message(update, context):
        return
    
    # Обработка кнопок меню
    if user_text == "📅 До годовщины":
        await days_command(update, context)
    elif user_text == "💝 Случайное сообщение":
        await love_command(update, context)
    elif user_text == "🎉 До праздников":
        await holidays_command(update, context)
    elif user_text == "📊 Дней вместе":
        await days_together_command(update, context)
    elif user_text == "👾 Никитка.AI":
        await nikitka_ai_command(update, context)
    elif any(word in user_text.lower() for word in ['привет', 'пивет', 'hi', 'здаров']):
        await update.message.reply_text("Привет, любимая)💕", reply_markup=create_main_keyboard())
    elif any(word in user_text.lower() for word in ['люблю', 'love', 'обожаю']):
        await update.message.reply_text("Я тебя тоже очень люблю))💕", reply_markup=create_main_keyboard())
    elif any(word in user_text.lower() for word in ['муаа', 'муа', 'целую']):
        await update.message.reply_text("Муа муа муаа муа муа муаа))💕", reply_markup=create_main_keyboard())
    elif any(word in user_text.lower() for word in ['скучаю', 'скучаешь', 'miss']):
        await update.message.reply_text("Я тоже очень по тебе скучаю) С нетерпением жду нашей встречи)) 💖", reply_markup=create_main_keyboard())
    else:
        await update.message.reply_text(
            'Я тебя не совсем понял, солнышко) 💕\n'
            'Используй кнопки меню внизу или напиши "привет" ❤️\n'
            'А еще лучше напиши мне в личку)',
            reply_markup=create_main_keyboard()
        )

# ================== ЕЖЕДНЕВНЫЕ УВЕДОМЛЕНИЯ ==================
async def send_daily_reminder(context: ContextTypes.DEFAULT_TYPE):
    """Ежедневное напоминание в 13:00 по Москве"""
    if not context.bot:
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
        except Exception as e:
            logger.error(f"Ошибка отправки в chat_id {chat_id}: {e}")
            CHAT_IDS.discard(chat_id)
            save_chat_ids()

async def send_holiday_reminders(context: ContextTypes.DEFAULT_TYPE):
    """Уведомления о праздниках в 00:00 по Москве"""
    if not context.bot:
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
    """Отправка сообщений во все чаты"""
    for chat_id in CHAT_IDS.copy():
        try:
            await context.bot.send_message(chat_id=chat_id, text=message)
            logger.info(f"{log_description} отправлено в chat_id: {chat_id}")
        except Exception as e:
            logger.error(f"Ошибка отправки {log_description} в chat_id {chat_id}: {e}")
            CHAT_IDS.discard(chat_id)
            save_chat_ids()

# ================== ГЛАВНАЯ ФУНКЦИЯ ==================
def main():
    """Запуск бота"""
    if not BOT_TOKEN:
        logger.error("❌ BOT_TOKEN не найден!")
        print("❌ ОШИБКА: BOT_TOKEN не найден!")
        print("💡 Решение: Добавьте переменную BOT_TOKEN в Railway")
        return
    
    # Проверяем наличие ключа DeepSeek
    if not DEEPSEEK_API_KEY:
        logger.warning("⚠️ DEEPSEEK_API_KEY не найден. Режим 'Никитка.AI' отключен.")
        print("⚠️  ВНИМАНИЕ: DEEPSEEK_API_KEY не найден")
        print("💡 Функция 'Никитка.AI' будет отключена")
        print("💡 Для включения добавьте DEEPSEEK_API_KEY в Railway Variables")
    
    try:
        application = Application.builder().token(BOT_TOKEN).build()
        job_queue = application.job_queue
        
        if job_queue is None:
            logger.error("JobQueue не инициализирована!")
            return
        
        # Обработчики команд
        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(CommandHandler("days", days_command))
        application.add_handler(CommandHandler("love", love_command))
        application.add_handler(CommandHandler("holidays", holidays_command))
        application.add_handler(CommandHandler("together", days_together_command))
        application.add_handler(CommandHandler("nikitka", nikitka_ai_command))
        
        # Обработчик текстовых сообщений
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        
        # Настройка ежедневных уведомлений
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
        
        print("=" * 50)
        print("✅ БОТ УСПЕШНО ЗАПУЩЕН!")
        print("=" * 50)
        print(f"👾 Никитка.AI: {'✅ ВКЛЮЧЕН' if nikitka_ai.enabled else '❌ ОТКЛЮЧЕН (нет API ключа)'}")
        print(f"📅 Обычные уведомления: 13:00 по Москве")
        print(f"🎉 Праздничные уведомления: 00:00 по Москве")
        print(f"💾 Сохранено chat_ids: {len(CHAT_IDS)}")
        print("=" * 50)
        print("🚀 Бот готов к работе! Теперь ваша девушка может написать боту")
        print("=" * 50)
        
        # Периодическое сохранение данных
        async def auto_save(context: ContextTypes.DEFAULT_TYPE):
            save_chat_ids()
            save_chat_histories()
        
        job_queue.run_repeating(auto_save, interval=300, first=10)  # Каждые 5 минут
        
        application.run_polling(allowed_updates=["message", "callback_query"])
        
    except Exception as e:
        logger.error(f"Ошибка при запуске бота: {e}")
        print(f"❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()


