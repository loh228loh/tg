import logging
import sqlite3
import random
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

print("=== АНОНИМНЫЙ ЧАТ БОТ ЗАПУЩЕН ===")

# ⚠️ ЗАМЕНИТЕ НА ВАШ ТОКЕН!
BOT_TOKEN = "8353166015:AAHISZYpvu5iHY8wgyZgvVbRE4Hca4jDtbU"

# Инициализация базы данных
def init_db():
    conn = sqlite3.connect('chat.db', check_same_thread=False)
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            gender TEXT,
            age INTEGER,
            interests TEXT,
            partner_id INTEGER,
            is_searching BOOLEAN DEFAULT FALSE,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✓ База данных инициализирована")

def get_db():
    return sqlite3.connect('chat.db', check_same_thread=False)

def ensure_user_exists(user_id, username):
    """Убеждаемся что пользователь существует в базе"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT 1 FROM users WHERE user_id = ?', (user_id,))
    if not cursor.fetchone():
        cursor.execute(
            'INSERT INTO users (user_id, username) VALUES (?, ?)',
            (user_id, username)
        )
        conn.commit()
        print(f"✓ Создан пользователь {user_id}")
    
    conn.close()

def update_user_profile(user_id, gender=None, age=None, interests=None):
    """Обновляем профиль пользователя"""
    conn = get_db()
    cursor = conn.cursor()
    
    if gender is not None:
        cursor.execute('UPDATE users SET gender = ? WHERE user_id = ?', (gender, user_id))
    if age is not None:
        cursor.execute('UPDATE users SET age = ? WHERE user_id = ?', (age, user_id))
    if interests is not None:
        cursor.execute('UPDATE users SET interests = ? WHERE user_id = ?', (interests, user_id))
    
    conn.commit()
    conn.close()

def set_searching_status(user_id, searching=True):
    """Устанавливаем статус поиска"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute(
        'UPDATE users SET is_searching = ? WHERE user_id = ?',
        (searching, user_id)
    )
    conn.commit()
    conn.close()
    
    print(f"✓ Пользователь {user_id} {'в поиске' if searching else 'не в поиске'}")

def find_available_partner(user_id):
    """Ищем доступного собеседника"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Ищем пользователей в поиске, исключая текущего
    cursor.execute('''
        SELECT user_id FROM users 
        WHERE user_id != ? 
        AND is_searching = TRUE 
        AND partner_id IS NULL
        LIMIT 10
    ''', (user_id,))
    
    partners = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    if partners:
        return random.choice(partners)
    return None

def create_chat(user1_id, user2_id):
    """Создаем чат между двумя пользователями"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Устанавливаем партнеров
    cursor.execute('UPDATE users SET partner_id = ?, is_searching = FALSE WHERE user_id = ?', (user2_id, user1_id))
    cursor.execute('UPDATE users SET partner_id = ?, is_searching = FALSE WHERE user_id = ?', (user1_id, user2_id))
    
    conn.commit()
    conn.close()
    
    print(f"✓ Создан чат между {user1_id} и {user2_id}")

def get_user_partner(user_id):
    """Получаем ID партнера пользователя"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT partner_id FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    
    return result[0] if result else None

def stop_chat(user_id):
    """Завершаем чат"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Получаем партнера
    cursor.execute('SELECT partner_id FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    
    partner_id = None
    if result and result[0]:
        partner_id = result[0]
        # Сбрасываем партнеров
        cursor.execute('UPDATE users SET partner_id = NULL WHERE user_id = ?', (user_id,))
        cursor.execute('UPDATE users SET partner_id = NULL WHERE user_id = ?', (partner_id,))
    
    conn.commit()
    conn.close()
    
    return partner_id

def get_searching_count():
    """Получаем количество пользователей в поиске"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_searching = TRUE')
    count = cursor.fetchone()[0]
    conn.close()
    
    return count

def get_total_users():
    """Получаем общее количество пользователей"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM users')
    count = cursor.fetchone()[0]
    conn.close()
    
    return count

# Обработчики команд
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user_exists(user.id, user.username)
    
    searching_count = get_searching_count()
    total_users = get_total_users()
    
    keyboard = [
        [InlineKeyboardButton("🔍 НАЧАТЬ ПОИСК", callback_data="search")],
        [InlineKeyboardButton("👤 МОЙ ПРОФИЛЬ", callback_data="profile")],
        [InlineKeyboardButton("📊 СТАТИСТИКА", callback_data="stats")],
        [InlineKeyboardButton("ℹ️ ПОМОЩЬ", callback_data="help")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"👋 Привет, {user.first_name}!\n\n"
        f"📊 *Статистика:*\n"
        f"• 🔍 В поиске: {searching_count} чел.\n"
        f"• 👥 Всего: {total_users} чел.\n\n"
        "💫 *Найди собеседника для анонимного общения!*",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def handle_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик кнопки поиска"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    ensure_user_exists(user_id, query.from_user.username)
    
    # Начинаем поиск
    set_searching_status(user_id, True)
    
    # Показываем начало поиска
    searching_count = get_searching_count()
    await query.edit_message_text(
        f"🔍 *Начинаем поиск...*\n\n"
        f"Сейчас в поиске: *{searching_count}* человек\n\n"
        "⏳ *Ищем подходящего собеседника...*",
        parse_mode='Markdown'
    )
    
    # Поиск в течение 30 секунд
    partner_found = False
    for attempt in range(15):
        # Проверяем доступных партнеров
        partner_id = find_available_partner(user_id)
        
        if partner_id:
            # Создаем чат
            create_chat(user_id, partner_id)
            partner_found = True
            
            # Уведомляем обоих пользователей
            success_message = (
                "✅ *Собеседник найден!*\n\n"
                "💬 *Теперь вы можете общаться анонимно!*\n\n"
                "📝 Просто напишите сообщение ниже 👇\n\n"
                "❌ */stop* - завершить чат"
            )
            
            await query.edit_message_text(success_message, parse_mode='Markdown')
            await context.bot.send_message(partner_id, success_message, parse_mode='Markdown')
            break
        
        # Обновляем статус поиска
        if attempt < 14:
            current_count = get_searching_count()
            await query.edit_message_text(
                f"🔍 *Ищем собеседника...* ({attempt + 1}/15)\n\n"
                f"👥 В поиске: *{current_count}* человек\n\n"
                "⏳ *Продолжаем поиск...*",
                parse_mode='Markdown'
            )
            await asyncio.sleep(2)
    
    if not partner_found:
        # Завершаем поиск
        set_searching_status(user_id, False)
        current_count = get_searching_count()
        
        keyboard = [
            [InlineKeyboardButton("🔄 ПОВТОРИТЬ ПОИСК", callback_data="search")],
            [InlineKeyboardButton("👤 НАСТРОИТЬ ПРОФИЛЬ", callback_data="profile")],
            [InlineKeyboardButton("🔙 ГЛАВНОЕ МЕНЮ", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "😔 *Не удалось найти собеседника*\n\n"
            f"*Статистика:*\n"
            f"• В поиске: {current_count} чел.\n"
            f"• Всего пользователей: {get_total_users()} чел.\n\n"
            "💡 *Попробуйте позже или пригласите друзей!*",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

async def handle_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик кнопки профиля"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    ensure_user_exists(user_id, query.from_user.username)
    
    # Получаем данные пользователя
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT gender, age, interests FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    
    gender = result[0] if result and result[0] else '❓ Не указан'
    age = result[1] if result and result[1] else '❓ Не указан'
    interests = result[2] if result and result[2] else '❓ Не указаны'
    
    keyboard = [
        [InlineKeyboardButton("👫 УКАЗАТЬ ПОЛ", callback_data="set_gender")],
        [InlineKeyboardButton("🎂 УКАЗАТЬ ВОЗРАСТ", callback_data="set_age")],
        [InlineKeyboardButton("🎯 ВЫБРАТЬ ИНТЕРЕСЫ", callback_data="set_interests")],
        [InlineKeyboardButton("🔙 НАЗАД", callback_data="main_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        f"👤 *Ваш профиль*\n\n"
        f"*👫 Пол:* {gender}\n"
        f"*🎂 Возраст:* {age}\n"
        f"*🎯 Интересы:* {interests}\n\n"
        "💡 *Заполните профиль для лучшего подбора собеседников!*",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def handle_set_gender(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик установки пола"""
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("👨 МУЖСКОЙ", callback_data="gender_male")],
        [InlineKeyboardButton("👩 ЖЕНСКИЙ", callback_data="gender_female")],
        [InlineKeyboardButton("🔙 НАЗАД", callback_data="profile")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "👫 *Выберите ваш пол:*",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def handle_set_age(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик установки возраста"""
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        "🎂 *Введите ваш возраст:*\n\n"
        "Отправьте число от 14 до 100\n\n"
        "*Пример:* 18 или 25",
        parse_mode='Markdown'
    )
    
    context.user_data['waiting_for_age'] = True

async def handle_set_interests(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик установки интересов"""
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("🎮 Игры", callback_data="interest_games")],
        [InlineKeyboardButton("🎵 Музыка", callback_data="interest_music")],
        [InlineKeyboardButton("🎬 Фильмы", callback_data="interest_movies")],
        [InlineKeyboardButton("📚 Книги", callback_data="interest_books")],
        [InlineKeyboardButton("⚽ Спорт", callback_data="interest_sports")],
        [InlineKeyboardButton("💻 Технологии", callback_data="interest_tech")],
        [InlineKeyboardButton("✅ ГОТОВО", callback_data="interests_done")],
        [InlineKeyboardButton("🔙 НАЗАД", callback_data="profile")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    current_interests = context.user_data.get('selected_interests', [])
    interests_text = ", ".join(current_interests) if current_interests else "не выбраны"
    
    await query.edit_message_text(
        f"🎯 *Выберите ваши интересы:*\n\n"
        f"*Текущий выбор:* {interests_text}\n\n"
        "Нажимайте на кнопки чтобы выбрать/убрать:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def handle_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик статистики"""
    query = update.callback_query
    await query.answer()
    
    searching_count = get_searching_count()
    total_users = get_total_users()
    
    keyboard = [[InlineKeyboardButton("🔙 НАЗАД", callback_data="main_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        f"📊 *Статистика чата*\n\n"
        f"*🔍 Пользователей в поиске:* {searching_count}\n"
        f"*👥 Всего зарегистрировано:* {total_users}\n\n"
        "💡 *Это реальные пользователи бота!*",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def handle_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик помощи"""
    query = update.callback_query
    await query.answer()
    
    keyboard = [[InlineKeyboardButton("🔙 НАЗАД", callback_data="main_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "ℹ️ *Помощь по боту*\n\n"
        "*📖 Как использовать:*\n"
        "1. Нажмите 'НАЧАТЬ ПОИСК'\n"
        "2. Дождитесь подключения собеседника\n"
        "3. Общайтесь анонимно!\n\n"
        "*⚡ Команды:*\n"
        "/start - главное меню\n"
        "/stop - выйти из чата\n\n"
        "💡 *Советы:*\n"
        "• Заполните профиль для лучших matches\n"
        "• Будьте вежливы с собеседниками",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    user_id = update.effective_user.id
    message_text = update.message.text
    
    # Обработка ввода возраста
    if context.user_data.get('waiting_for_age'):
        try:
            age = int(message_text)
            if 14 <= age <= 100:
                update_user_profile(user_id, age=age)
                await update.message.reply_text(
                    f"✅ *Возраст установлен: {age} лет*",
                    parse_mode='Markdown'
                )
                context.user_data['waiting_for_age'] = False
                
                # Возвращаем в профиль
                await handle_profile(update, context)
            else:
                await update.message.reply_text("❌ *Возраст должен быть от 14 до 100 лет*")
        except ValueError:
            await update.message.reply_text("❌ *Пожалуйста, введите число*")
        return
    
    # Пересылка сообщений в чате
    partner_id = get_user_partner(user_id)
    
    if partner_id:
        # Отправляем сообщение партнеру
        await context.bot.send_message(partner_id, f"💬 {message_text}")
    else:
        keyboard = [[InlineKeyboardButton("🔍 НАЧАТЬ ПОИСК", callback_data="search")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "💡 *У вас нет активного чата*\n\n"
            "Найдите собеседника чтобы начать общение!",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

async def stop_chat_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /stop"""
    user_id = update.effective_user.id
    
    partner_id = stop_chat(user_id)
    
    if partner_id:
        await update.message.reply_text(
            "❌ *Чат завершен*\n\n"
            "Вы можете найти нового собеседника!",
            parse_mode='Markdown'
        )
        
        # Уведомляем партнера
        await context.bot.send_message(
            partner_id,
            "❌ *Собеседник покинул чат*\n\n"
            "Найдите нового партнера для общения!",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text("🤷 *У вас нет активного чата*")

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Главный обработчик callback запросов"""
    query = update.callback_query
    data = query.data
    
    print(f"Обработка callback: {data} от пользователя {query.from_user.id}")
    
    # Основное меню
    if data == "main_menu":
        await start(update, context)
    
    # Поиск
    elif data == "search":
        await handle_search(update, context)
    
    # Профиль
    elif data == "profile":
        await handle_profile(update, context)
    
    # Статистика и помощь
    elif data == "stats":
        await handle_stats(update, context)
    elif data == "help":
        await handle_help(update, context)
    
    # Настройки профиля
    elif data == "set_gender":
        await handle_set_gender(update, context)
    elif data == "set_age":
        await handle_set_age(update, context)
    elif data == "set_interests":
        await handle_set_interests(update, context)
    
    # Обработка выбора пола
    elif data in ["gender_male", "gender_female"]:
        gender = "👨 Мужской" if data == "gender_male" else "👩 Женский"
        update_user_profile(query.from_user.id, gender=gender)
        await query.edit_message_text(f"✅ *Пол установлен: {gender}*", parse_mode='Markdown')
        await handle_profile(update, context)
    
    # Обработка интересов
    elif data.startswith('interest_'):
        if data == "interests_done":
            selected_interests = context.user_data.get('selected_interests', [])
            if selected_interests:
                update_user_profile(query.from_user.id, interests=", ".join(selected_interests))
                await query.edit_message_text(
                    f"✅ *Интересы сохранены:*\n{', '.join(selected_interests)}",
                    parse_mode='Markdown'
                )
            await handle_profile(update, context)
        else:
            interest_map = {
                'interest_games': '🎮 Игры',
                'interest_music': '🎵 Музыка',
                'interest_movies': '🎬 Фильмы',
                'interest_books': '📚 Книги',
                'interest_sports': '⚽ Спорт',
                'interest_tech': '💻 Технологии'
            }
            
            interest = interest_map[data]
            if 'selected_interests' not in context.user_data:
                context.user_data['selected_interests'] = []
            
            if interest in context.user_data['selected_interests']:
                context.user_data['selected_interests'].remove(interest)
            else:
                context.user_data['selected_interests'].append(interest)
            
            await handle_set_interests(update, context)

def main():
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ ЗАМЕНИТЕ BOT_TOKEN на ваш реальный токен!")
        return
    
    # Инициализация базы данных
    init_db()
    
    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Добавляем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stop", stop_chat_command))
    application.add_handler(CallbackQueryHandler(handle_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("🚀 Бот запущен и готов к работе!")
    print("💾 Используется SQLite база данных")
    print("👥 Гарантированно работает для нескольких пользователей")
    application.run_polling()

if __name__ == '__main__':
    main()