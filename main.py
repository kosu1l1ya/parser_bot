import asyncio
import logging
import time
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ParseMode
from aiogram.utils.keyboard import InlineKeyboardBuilder

from parser import MortgageNewsParser
from cache import NewsCache
import config

# Настройка
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=config.BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
parser = MortgageNewsParser()
cache = NewsCache()

# ========== КЛАВИАТУРЫ ==========

def get_main_keyboard():
    """Главное меню с кнопками"""
    builder = InlineKeyboardBuilder()
    
    builder.button(text="📰 Свежие новости", callback_data="fresh_news")
    builder.button(text="🎯 Только новые", callback_data="new_news")
    builder.button(text="📊 По категориям", callback_data="categories")
    builder.button(text="📈 Статистика", callback_data="stats")
    builder.button(text="🔄 Обновить все", callback_data="refresh_all")
    builder.button(text="🗑️ Очистить историю", callback_data="clear_history")
    builder.button(text="ℹ️ Помощь", callback_data="help")
    
    builder.adjust(2, 2, 2, 1)  # Распределяем по строкам
    return builder.as_markup()

def get_news_keyboard(show_back=True):
    """Клавиатура для новостей"""
    builder = InlineKeyboardBuilder()
    
    builder.button(text="🔄 Ещё новости", callback_data="more_news")
    builder.button(text="🎯 Только новые", callback_data="new_news")
    builder.button(text="📊 По категориям", callback_data="categories")
    
    if show_back:
        builder.button(text="🏠 Главное меню", callback_data="main_menu")
    
    builder.adjust(2, 1) if show_back else builder.adjust(3)
    return builder.as_markup()

def get_categories_keyboard(categories):
    """Клавиатура с категориями"""
    builder = InlineKeyboardBuilder()
    
    for category in categories:
        builder.button(text=category, callback_data=f"category_{category}")
    
    builder.button(text="🏠 Главное меню", callback_data="main_menu")
    builder.adjust(2)
    return builder.as_markup()

# ========== ОБРАБОТЧИКИ КОМАНД ==========

@dp.message(Command("start"))
async def start_command(message: Message):
    """Главное меню"""
    welcome = """
<b>🏠 Умный парсер новостей об ипотеке</b>

Я собираю самые свежие новости об ипотеке в России и показываю их в удобном формате.

<b>Что я умею:</b>
• 📰 Показывать свежие новости
• 🎯 Фильтровать только новые для вас
• 📊 Сортировать по категориям
• 📈 Вести статистику просмотров
• 🗑️ Забывать просмотренное

<b>Выберите действие:</b>
"""
    await message.answer(welcome, reply_markup=get_main_keyboard())

@dp.message(Command("help"))
async def help_command(message: Message):
    """Помощь"""
    help_text = """
<b>ℹ️ Помощь по использованию бота</b>

<b>Основные функции:</b>
• <b>Свежие новости</b> - 8 последних новостей
• <b>Только новые</b> - то, что вы еще не видели
• <b>По категориям</b> - фильтр по темам
• <b>Статистика</b> - ваша активность
• <b>Обновить все</b> - принудительное обновление
• <b>Очистить историю</b> - забыть просмотренное

<b>Как это работает:</b>
1. Бот парсит РИА Новости
2. Фильтрует по теме ипотеки
3. Определяет категории
4. Запоминает просмотренное
5. Показывает в удобном формате

<b>Источник:</b> ria.ru
"""
    await message.answer(help_text, reply_markup=get_main_keyboard())

# ========== ОБРАБОТЧИКИ КНОПОК ==========

@dp.callback_query(F.data == "main_menu")
async def main_menu_handler(callback: types.CallbackQuery):
    """Главное меню"""
    await callback.answer()
    await start_command(callback.message)

@dp.callback_query(F.data == "fresh_news")
async def fresh_news_handler(callback: types.CallbackQuery):
    """Свежие новости"""
    await callback.answer("Загружаю свежие новости...")
    await show_news(callback.message, callback.from_user.id, only_new=False)

@dp.callback_query(F.data == "new_news")
async def new_news_handler(callback: types.CallbackQuery):
    """Только новые новости"""
    await callback.answer("Ищу новые для вас новости...")
    await show_news(callback.message, callback.from_user.id, only_new=True)

@dp.callback_query(F.data == "more_news")
async def more_news_handler(callback: types.CallbackQuery):
    """Ещё новости"""
    await callback.answer("Загружаю ещё новости...")
    await show_news(callback.message, callback.from_user.id, only_new=False, offset=8)

@dp.callback_query(F.data == "categories")
async def categories_handler(callback: types.CallbackQuery):
    """Выбор категорий"""
    await callback.answer("Загружаю категории...")
    
    # Получаем новости для определения категорий
    news = await asyncio.to_thread(parser.get_mortgage_news, 20)
    categories = parser.get_categories(news)
    
    if categories:
        text = "📊 <b>Выберите категорию:</b>\n\n"
        for cat in categories:
            text += f"• {cat}\n"
        
        await callback.message.edit_text(text, reply_markup=get_categories_keyboard(categories))
    else:
        await callback.message.edit_text(
            "📭 <b>Категории не найдены</b>\n\nПопробуйте позже.",
            reply_markup=get_news_keyboard()
        )

@dp.callback_query(F.data.startswith("category_"))
async def category_handler(callback: types.CallbackQuery):
    """Новости по категории"""
    category = callback.data.replace("category_", "")
    await callback.answer(f"Загружаю {category}...")
    
    news = await asyncio.to_thread(parser.get_mortgage_news, 20)
    
    if news:
        formatted = parser.format_news(news, category)
        await callback.message.edit_text(formatted, reply_markup=get_news_keyboard())
    else:
        await callback.message.edit_text(
            f"📭 <b>Нет новостей в категории '{category}'</b>",
            reply_markup=get_news_keyboard()
        )

@dp.callback_query(F.data == "stats")
async def stats_handler(callback: types.CallbackQuery):
    """Статистика"""
    user_id = callback.from_user.id
    stats = cache.get_statistics(user_id)
    
    history_size = cache.get_user_history_size(user_id)
    
    stats_text = f"""
<b>📈 Ваша статистика</b>

<b>Ваша активность:</b>
• Запросов новостей: {stats['user_requests']}
• Просмотрено новостей: {stats['user_shown']}
• В памяти: {history_size} новостей

<b>Общая статистика:</b>
• Всего запросов: {stats['total_requests']}
• Всего показано: {stats['total_shown']}
• Пользователей: {stats['total_users']}

<i>Данные сохраняются между запусками бота</i>
"""
    await callback.message.edit_text(stats_text, reply_markup=get_main_keyboard())
    await callback.answer()

@dp.callback_query(F.data == "refresh_all")
async def refresh_all_handler(callback: types.CallbackQuery):
    """Обновить все"""
    await callback.answer("Полностью обновляю новости...")
    
    # Сбрасываем кэш парсера
    parser.cached_news = []
    parser.last_fetch_time = 0
    
    await show_news(callback.message, callback.from_user.id, only_new=False)
    await callback.answer("✅ Новости обновлены!")

@dp.callback_query(F.data == "clear_history")
async def clear_history_handler(callback: types.CallbackQuery):
    """Очистить историю"""
    user_id = callback.from_user.id
    
    if cache.clear_history(user_id):
        text = "✅ <b>История очищена!</b>\n\nТеперь все новости будут для вас новыми."
    else:
        text = "📭 <b>История уже пуста</b>\n\nНечего очищать."
    
    await callback.message.edit_text(text, reply_markup=get_main_keyboard())
    await callback.answer("✅ История очищена!" if "уже пуста" not in text else "📭 Нечего очищать")

@dp.callback_query(F.data == "help")
async def help_button_handler(callback: types.CallbackQuery):
    """Помощь по кнопке"""
    await callback.answer()
    await help_command(callback.message)

# ========== ОСНОВНАЯ ФУНКЦИЯ ==========

async def show_news(message: types.Message, user_id: int, only_new=False, offset=0):
    """Показывает новости"""
    try:
        if only_new:
            await message.edit_text("🎯 <i>Ищу новые для вас новости...</i>")
        else:
            await message.edit_text("📰 <i>Загружаю свежие новости...</i>")
        
        # Получаем новости
        all_news = await asyncio.to_thread(parser.get_mortgage_news, 20)
        
        if not all_news:
            await message.edit_text(
                "😔 <b>Не удалось загрузить новости</b>\n\n"
                "Проверьте интернет-соединение и попробуйте позже.",
                reply_markup=get_news_keyboard()
            )
            return
        
        if only_new:
            # Фильтруем новые
            filtered_news = cache.get_new_news(user_id, all_news)
            
            if filtered_news:
                news_to_show = filtered_news
                note = f"🎯 <b>НОВЫЕ ДЛЯ ВАС НОВОСТИ</b>\n\n"
            else:
                news_to_show = all_news[:8]
                note = f"📌 <b>НОВЫХ НЕТ, ПОКАЗЫВАЮ СВЕЖИЕ</b>\n\n"
        else:
            news_to_show = all_news[offset:offset+8]
            note = f"📰 <b>СВЕЖИЕ НОВОСТИ</b>\n\n"
        
        # Сохраняем в кэш (только если есть что сохранять)
        if news_to_show:
            cache.add_shown_news(user_id, news_to_show)
        
        # Форматируем
        formatted = parser.format_news(news_to_show)
        full_text = note + formatted if news_to_show else "📭 <b>Новости не найдены</b>"
        
        
        # Добавляем информацию о фильтрации
        if only_new and filtered_news:
            full_text += f"\n\n<i>Отфильтровано: {len(filtered_news)} из {len(all_news)} новостей</i>"
        
        await message.edit_text(
            full_text,
            reply_markup=get_news_keyboard(),
            disable_web_page_preview=True
        )
        
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await message.edit_text(
            "⚠️ <b>Произошла ошибка</b>\n\nПопробуйте позже или выберите другое действие.",
            reply_markup=get_main_keyboard()
        )

# ========== ЗАПУСК ==========

async def main():
    """Запуск бота"""
    print("=" * 60)
    print("🤖 УМНЫЙ ПАРСЕР НОВОСТЕЙ ОБ ИПОТЕКЕ")
    print("=" * 60)
    print("Функционал:")
    print("• Свежие новости (8+ штук)")
    print("• Фильтр 'Только новые'")
    print("• Сортировка по категориям")
    print("• Статистика просмотров")
    print("• Очистка истории")
    print("=" * 60)
    print("Бот запущен! Используйте /start")
    print("=" * 60)
    
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    if not config.BOT_TOKEN or "ваш_токен" in config.BOT_TOKEN:
        print("❌ Настройте BOT_TOKEN в файле .env")
        exit(1)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")