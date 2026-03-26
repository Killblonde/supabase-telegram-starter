import asyncio
import os
import json

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from dotenv import load_dotenv
from supabase import create_client, Client
from openai import OpenAI

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
openai_client = OpenAI(api_key=OPENAI_API_KEY)


def get_user(telegram_id: int):
    result = supabase.table("users").select("*").eq("telegram_id", telegram_id).execute()
    return result.data[0] if result.data else None


def create_user(telegram_id: int, username: str, first_name: str):
    result = supabase.table("users").insert({
        "telegram_id": telegram_id,
        "username": username or "",
        "first_name": first_name or "Друг",
        "user_type": "trial"
    }).execute()
    return result.data[0] if result.data else None


def get_user_goals(user_id: int):
    result = supabase.table("goals").select("*").eq("user_id", user_id).eq("status", "active").execute()
    return result.data


def create_goal(user_id: int, title: str):
    result = supabase.table("goals").insert({
        "user_id": user_id,
        "title": title,
        "status": "active"
    }).execute()
    return result.data[0] if result.data else None


def create_steps(goal_id: int, steps: list):
    for i, step_title in enumerate(steps, 1):
        supabase.table("steps").insert({
            "goal_id": goal_id,
            "title": step_title,
            "step_order": i,
            "status": "pending"
        }).execute()


def get_goal_steps(goal_id: int):
    result = supabase.table("steps").select("*").eq("goal_id", goal_id).order("step_order").execute()
    return result.data


def get_pending_steps_for_goal(goal_id: int):
    result = supabase.table("steps").select("*").eq("goal_id", goal_id).eq("status", "pending").order("step_order").execute()
    return result.data


def mark_step_done(step_id: int):
    supabase.table("steps").update({"status": "done"}).eq("id", step_id).execute()


def get_goal_by_id(goal_id: int):
    result = supabase.table("goals").select("*").eq("id", goal_id).execute()
    return result.data[0] if result.data else None


def decompose_goal_with_ai(goal_text: str) -> list:
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": """Ты помощник для декомпозиции целей. 
Разбей цель пользователя на 5-7 конкретных, выполнимых шагов.
Каждый шаг должен быть понятным действием.
Отвечай ТОЛЬКО JSON массивом строк, без пояснений.
Пример: ["Шаг 1", "Шаг 2", "Шаг 3"]"""
                },
                {
                    "role": "user",
                    "content": f"Разбей эту цель на шаги: {goal_text}"
                }
            ],
            temperature=0.7,
            max_tokens=500
        )
        steps_text = response.choices[0].message.content.strip()
        steps = json.loads(steps_text)
        return steps
    except Exception as e:
        print(f"AI Error: {e}")
        return []


@dp.message(Command("start"))
async def cmd_start(message: Message):
    user = get_user(message.from_user.id)
    if user:
        await message.answer(
            f"🌟 С возвращением, {message.from_user.first_name}!\n\n"
            f"/goal — поставить новую цель\n"
            f"/status — посмотреть прогресс\n"
            f"/done — отметить шаг выполненным\n"
            f"/help — помощь"
        )
    else:
        create_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
        await message.answer(
            f"🌟 Привет, {message.from_user.first_name}!\n\n"
            f"Я Estrela — твой AI-помощник для достижения целей.\n\n"
            f"✨ Я разобью твою цель на понятные шаги с помощью AI!\n\n"
            f"Напиши /goal чтобы начать!"
        )


@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "📚 Команды Estrela:\n\n"
        "/goal — поставить новую цель\n"
        "/status — посмотреть цели и шаги\n"
        "/done — отметить шаг выполненным\n"
        "/help — эта справка\n\n"
        "Вопросы? Пиши в поддержку"
    )


@dp.message(Command("goal"))
async def cmd_goal(message: Message):
    user = get_user(message.from_user.id)
    if not user:
        await message.answer("Сначала напиши /start")
        return
    await message.answer(
        "🎯 Опиши свою цель:\n\n"
        "Например: Выучить английский до B2\n\n"
        "AI разобьёт её на конкретные шаги!"
    )


@dp.message(Command("status"))
async def cmd_status(message: Message):
    user = get_user(message.from_user.id)
    if not user:
        await message.answer("Сначала напиши /start")
        return
    
    goals = get_user_goals(user["id"])
    if not goals:
        await message.answer("📭 У тебя пока нет целей.\n\nНапиши /goal")
        return
    
    response = "📊 Твои цели:\n\n"
    for goal in goals:
        steps = get_goal_steps(goal["id"])
        done_count = len([s for s in steps if s["status"] == "done"])
        total_count = len(steps)
        progress = f"[{done_count}/{total_count}]" if steps else ""
        
        response += f"🎯 <b>{goal['title']}</b> {progress}\n"
        if steps:
            for step in steps:
                status_icon = "✅" if step["status"] == "done" else "⬜"
                response += f"   {status_icon} {step['title']}\n"
        response += "\n"
    
    await message.answer(response, parse_mode="HTML")


@dp.message(Command("done"))
async def cmd_done(message: Message):
    user = get_user(message.from_user.id)
    if not user:
        await message.answer("Сначала напиши /start")
        return
    
    goals = get_user_goals(user["id"])
    
    # Фильтруем цели у которых есть невыполненные шаги
    goals_with_pending = []
    for goal in goals:
        pending = get_pending_steps_for_goal(goal["id"])
        if pending:
            goals_with_pending.append(goal)
    
    if not goals_with_pending:
        await message.answer("🎉 Все шаги выполнены!\n\nНапиши /goal для новой цели.")
        return
    
    # Показываем список целей для выбора
    buttons = []
    for goal in goals_with_pending:
        steps = get_goal_steps(goal["id"])
        done_count = len([s for s in steps if s["status"] == "done"])
        total_count = len(steps)
        
        title = goal["title"]
        if len(title) > 25:
            title = title[:25] + "..."
        
        buttons.append([InlineKeyboardButton(
            text=f"🎯 {title} [{done_count}/{total_count}]",
            callback_data=f"goal_{goal['id']}"
        )])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    await message.answer(
        "✅ Выбери цель:\n\nПо какой цели выполнен шаг?",
        reply_markup=keyboard
    )


@dp.callback_query(F.data.startswith("goal_"))
async def process_goal_select(callback: CallbackQuery):
    goal_id = int(callback.data.split("_")[1])
    goal = get_goal_by_id(goal_id)
    pending_steps = get_pending_steps_for_goal(goal_id)
    
    if not pending_steps:
        await callback.message.edit_text("🎉 Все шаги этой цели выполнены!")
        await callback.answer()
        return
    
    # Показываем шаги этой цели
    buttons = []
    for i, step in enumerate(pending_steps, 1):
        buttons.append([InlineKeyboardButton(
            text=f"⬜ {i}. {step['title']}",
            callback_data=f"done_{step['id']}_{goal_id}"
        )])
    
    # Кнопка назад
    buttons.append([InlineKeyboardButton(
        text="◀️ Назад к целям",
        callback_data="back_to_goals"
    )])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    await callback.message.edit_text(
        f"🎯 <b>{goal['title']}</b>\n\nКакой шаг выполнен?",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


@dp.callback_query(F.data == "back_to_goals")
async def process_back_to_goals(callback: CallbackQuery):
    # Получаем пользователя через сообщение
    user = get_user(callback.from_user.id)
    if not user:
        await callback.answer("Ошибка")
        return
    
    goals = get_user_goals(user["id"])
    
    goals_with_pending = []
    for goal in goals:
        pending = get_pending_steps_for_goal(goal["id"])
        if pending:
            goals_with_pending.append(goal)
    
    if not goals_with_pending:
        await callback.message.edit_text("🎉 Все шаги выполнены!")
        await callback.answer()
        return
    
    buttons = []
    for goal in goals_with_pending:
        steps = get_goal_steps(goal["id"])
        done_count = len([s for s in steps if s["status"] == "done"])
        total_count = len(steps)
        
        title = goal["title"]
        if len(title) > 25:
            title = title[:25] + "..."
        
        buttons.append([InlineKeyboardButton(
            text=f"🎯 {title} [{done_count}/{total_count}]",
            callback_data=f"goal_{goal['id']}"
        )])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    await callback.message.edit_text(
        "✅ Выбери цель:\n\nПо какой цели выполнен шаг?",
        reply_markup=keyboard
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("done_"))
async def process_done(callback: CallbackQuery):
    parts = callback.data.split("_")
    step_id = int(parts[1])
    goal_id = int(parts[2])
    
    mark_step_done(step_id)
    
    # Проверяем остались ли ещё шаги
    pending_steps = get_pending_steps_for_goal(goal_id)
    goal = get_goal_by_id(goal_id)
    steps = get_goal_steps(goal_id)
    done_count = len([s for s in steps if s["status"] == "done"])
    total_count = len(steps)
    
    if not pending_steps:
        await callback.message.edit_text(
            f"🎉 Поздравляю! Цель <b>{goal['title']}</b> выполнена!\n\n"
            f"Все {total_count} шагов завершены! 🏆\n\n"
            f"/goal — новая цель\n"
            f"/status — все цели",
            parse_mode="HTML"
        )
    else:
        # Показываем оставшиеся шаги
        buttons = []
        for i, step in enumerate(pending_steps, 1):
            buttons.append([InlineKeyboardButton(
                text=f"⬜ {i}. {step['title']}",
                callback_data=f"done_{step['id']}_{goal_id}"
            )])
        
        buttons.append([InlineKeyboardButton(
            text="◀️ Назад к целям",
            callback_data="back_to_goals"
        )])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
        
        await callback.message.edit_text(
            f"✅ Отлично! [{done_count}/{total_count}]\n\n"
            f"🎯 <b>{goal['title']}</b>\n\n"
            f"Какой следующий шаг выполнен?",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    await callback.answer("Шаг выполнен! 🎉")


@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text(message: Message):
    user = get_user(message.from_user.id)
    if not user:
        await message.answer("Напиши /start чтобы начать!")
        return
    
    await message.answer("🤖 Анализирую цель и создаю план...")
    
    steps = decompose_goal_with_ai(message.text)
    
    if not steps:
        await message.answer("Не удалось разбить цель. Попробуй сформулировать иначе.")
        return
    
    goal = create_goal(user["id"], message.text)
    if goal:
        create_steps(goal["id"], steps)
        
        steps_text = "\n".join([f"   {i}. {s}" for i, s in enumerate(steps, 1)])
        await message.answer(
            f"✅ Цель сохранена!\n\n"
            f"🎯 <b>{message.text}</b>\n\n"
            f"📋 План действий:\n{steps_text}\n\n"
            f"/done — отметить шаг выполненным\n"
            f"/status — посмотреть все цели",
            parse_mode="HTML"
        )
    else:
        await message.answer("Ошибка сохранения. Попробуй ещё раз.")


async def main():
    print("🌟 Estrela Bot с AI запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
