"""
StudyFlow AI — Telegram Bot MVP (Demo Mode)
Run: pip install python-telegram-bot==20.7
     BOT_TOKEN=your_token python bot.py
"""

import asyncio
import logging
import os
import json
import random
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes, ConversationHandler
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# ── States ────────────────────────────────────────────────────────────────────
QUIZ, RESULT = range(2)

# ── In-memory DB ──────────────────────────────────────────────────────────────
users: dict[int, dict] = {}

# ── Question Bank ─────────────────────────────────────────────────────────────
QUESTIONS = [
    {
        "id": 1,
        "topic": "Алгебра",
        "subtopic": "Квадратные уравнения",
        "difficulty": "easy",
        "text": "Реши уравнение: x² - 5x + 6 = 0\n\nКорни уравнения:",
        "options": ["x = 2 и x = 3", "x = -2 и x = -3", "x = 1 и x = 6", "x = -1 и x = -6"],
        "correct": 0,
        "hint": "Используй формулу дискриминанта: D = b² - 4ac",
        "explanation": "D = 25 - 24 = 1. x₁ = (5+1)/2 = 3, x₂ = (5-1)/2 = 2. Ответ: x = 2 и x = 3 ✓"
    },
    {
        "id": 2,
        "topic": "Геометрия",
        "subtopic": "Теорема Пифагора",
        "difficulty": "easy",
        "text": "В прямоугольном треугольнике катеты равны 3 и 4.\nЧему равна гипотенуза?",
        "options": ["5", "6", "7", "√7"],
        "correct": 0,
        "hint": "c² = a² + b²",
        "explanation": "c² = 3² + 4² = 9 + 16 = 25. c = 5 ✓"
    },
    {
        "id": 3,
        "topic": "Алгебра",
        "subtopic": "Степени и логарифмы",
        "difficulty": "medium",
        "text": "Вычисли: log₂(32) = ?",
        "options": ["4", "5", "6", "16"],
        "correct": 1,
        "hint": "log₂(32) = log₂(2⁵)",
        "explanation": "32 = 2⁵, поэтому log₂(32) = 5 ✓"
    },
    {
        "id": 4,
        "topic": "Алгебра",
        "subtopic": "Прогрессии",
        "difficulty": "medium",
        "text": "Первый член геометрической прогрессии равен 2,\nзнаменатель = 3. Найди 4-й член.",
        "options": ["18", "54", "27", "16"],
        "correct": 1,
        "hint": "aₙ = a₁ · qⁿ⁻¹",
        "explanation": "a₄ = 2 · 3³ = 2 · 27 = 54 ✓"
    },
    {
        "id": 5,
        "topic": "Геометрия",
        "subtopic": "Площади фигур",
        "difficulty": "easy",
        "text": "Площадь круга с радиусом 5 равна:",
        "options": ["10π", "25π", "5π", "50π"],
        "correct": 1,
        "hint": "S = πr²",
        "explanation": "S = π · 5² = 25π ✓"
    },
    {
        "id": 6,
        "topic": "Тригонометрия",
        "subtopic": "Основные значения",
        "difficulty": "medium",
        "text": "Чему равно sin(30°)?",
        "options": ["√3/2", "1/2", "√2/2", "1"],
        "correct": 1,
        "hint": "Запомни таблицу значений: 0°, 30°, 45°, 60°, 90°",
        "explanation": "sin(30°) = 1/2 — базовое значение из таблицы ✓"
    },
    {
        "id": 7,
        "topic": "Алгебра",
        "subtopic": "Системы уравнений",
        "difficulty": "hard",
        "text": "Реши систему:\n2x + y = 7\nx - y = 2",
        "options": ["x=3, y=1", "x=2, y=3", "x=4, y=-1", "x=1, y=5"],
        "correct": 0,
        "hint": "Сложи уравнения, чтобы устранить y",
        "explanation": "Складываем: 3x = 9 → x = 3. Тогда y = 7-6 = 1. Ответ: x=3, y=1 ✓"
    },
    {
        "id": 8,
        "topic": "Тригонометрия",
        "subtopic": "Формулы приведения",
        "difficulty": "hard",
        "text": "Упрости: cos(180° - α) = ?",
        "options": ["cos α", "-cos α", "sin α", "-sin α"],
        "correct": 1,
        "hint": "Используй формулу приведения для угла (180° - α)",
        "explanation": "cos(180° - α) = -cos α — формула приведения ✓"
    },
    {
        "id": 9,
        "topic": "Алгебра",
        "subtopic": "Неравенства",
        "difficulty": "medium",
        "text": "Реши неравенство: 2x - 6 > 0",
        "options": ["x > 3", "x < 3", "x > -3", "x ≥ 3"],
        "correct": 0,
        "hint": "Перенеси -6 вправо, затем раздели на 2",
        "explanation": "2x > 6 → x > 3 ✓"
    },
    {
        "id": 10,
        "topic": "Геометрия",
        "subtopic": "Объёмы тел",
        "difficulty": "hard",
        "text": "Объём куба со стороной 3 см равен:",
        "options": ["9 см³", "18 см³", "27 см³", "81 см³"],
        "correct": 2,
        "hint": "V = a³",
        "explanation": "V = 3³ = 27 см³ ✓"
    },
]

TOPIC_WEIGHTS = {
    "Алгебра": ["Квадратные уравнения", "Системы уравнений", "Неравенства", "Степени и логарифмы", "Прогрессии"],
    "Геометрия": ["Теорема Пифагора", "Площади фигур", "Объёмы тел"],
    "Тригонометрия": ["Основные значения", "Формулы приведения"],
}

STUDY_PLAN_TEMPLATES = {
    "Алгебра": [
        ("День 1–2", "Квадратные уравнения", "Реши 10 уравнений: задачник стр. 45–47"),
        ("День 3–4", "Системы уравнений", "Метод подстановки и сложения: 8 систем"),
        ("День 5–6", "Неравенства", "Числовая ось и интервальный метод: 10 задач"),
        ("День 7",   "Повторение",  "Смешанный тест: 20 заданий из всех тем"),
    ],
    "Геометрия": [
        ("День 1–2", "Теорема Пифагора", "Прямоугольные треугольники: 8 задач"),
        ("День 3–4", "Площади фигур",    "Площади: треугольник, круг, трапеция — 10 задач"),
        ("День 5–6", "Объёмы тел",       "Куб, параллелепипед, цилиндр — 6 задач"),
        ("День 7",   "Повторение",        "Комбинированные задачи из ЕНТ: 15 задач"),
    ],
    "Тригонометрия": [
        ("День 1–2", "Таблица значений",    "Выучить значения sin/cos/tg для 0°,30°,45°,60°,90°"),
        ("День 3–4", "Формулы приведения",  "Отработать все 4 формулы приведения: 12 примеров"),
        ("День 5–6", "Тригонометр. уравн.", "Простейшие уравнения: sin x = a, cos x = a"),
        ("День 7",   "Повторение",          "ЕНТ-задачи по тригонометрии: 15 штук"),
    ],
}

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_user(uid: int) -> dict:
    if uid not in users:
        users[uid] = {
            "quiz_index": 0,
            "answers": [],
            "score": 0,
            "wrong_topics": [],
            "start_time": None,
            "completed": False,
            "streak": 0,
            "last_active": None,
        }
    return users[uid]

def build_question_keyboard(q_index: int) -> InlineKeyboardMarkup:
    q = QUESTIONS[q_index]
    buttons = [
        [InlineKeyboardButton(f"{['A','B','C','D'][i]}. {opt}", callback_data=f"ans_{q_index}_{i}")]
        for i, opt in enumerate(q["options"])
    ]
    buttons.append([InlineKeyboardButton("💡 Подсказка", callback_data=f"hint_{q_index}")])
    return InlineKeyboardMarkup(buttons)

def analyze_results(user: dict) -> dict:
    answers = user["answers"]
    score = sum(1 for a in answers if a["correct"])
    total = len(QUESTIONS)
    pct = round(score / total * 100)

    wrong_topics = {}
    for a in answers:
        if not a["correct"]:
            q = QUESTIONS[a["q_index"]]
            t = q["topic"]
            wrong_topics[t] = wrong_topics.get(t, 0) + 1

    weak_topics = sorted(wrong_topics.items(), key=lambda x: -x[1])

    if pct >= 80:
        level = "Отлично 🏆"
        advice = "Сильная база! Фокусируйся на задачах повышенной сложности."
    elif pct >= 60:
        level = "Хорошо 💪"
        advice = "Есть пробелы — план ниже поможет их закрыть за 2 недели."
    elif pct >= 40:
        level = "Средне ⚠️"
        advice = "Нужно систематическое повторение. Начни с самых слабых тем."
    else:
        level = "Нужна работа 🔥"
        advice = "Не расстраивайся! За 3 недели интенсивной работы всё нагонишь."

    return {
        "score": score,
        "total": total,
        "pct": pct,
        "level": level,
        "advice": advice,
        "weak_topics": weak_topics,
        "wrong_topics": wrong_topics,
    }

def build_study_plan(analysis: dict) -> str:
    weak = [t for t, _ in analysis["weak_topics"]]
    if not weak:
        weak = list(TOPIC_WEIGHTS.keys())

    lines = ["📅 *Персональный план на 2 недели:*\n"]
    day_offset = 0
    for topic in weak[:2]:
        if topic in STUDY_PLAN_TEMPLATES:
            lines.append(f"*📚 Блок: {topic}*")
            for period, subtopic, task in STUDY_PLAN_TEMPLATES[topic]:
                lines.append(f"  {period}: _{subtopic}_ — {task}")
            lines.append("")

    lines.append("*🎯 Итоговая неделя:*")
    lines.append("  День 8–12: Решай ЕНТ-тесты прошлых лет (по 25 задач/день)")
    lines.append("  День 13: Разбор ошибок и повторение слабых мест")
    lines.append("  День 14: Финальный контрольный тест 📝")
    return "\n".join(lines)

def progress_bar(pct: int) -> str:
    filled = round(pct / 10)
    return "▓" * filled + "░" * (10 - filled)

# ── Handlers ──────────────────────────────────────────────────────────────────

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    name = update.effective_user.first_name or "ученик"
    user = get_user(uid)

    # Update streak
    today = datetime.now().date()
    if user["last_active"]:
        last = datetime.fromisoformat(user["last_active"]).date()
        if last == today - timedelta(days=1):
            user["streak"] += 1
        elif last != today:
            user["streak"] = 1
    else:
        user["streak"] = 1
    user["last_active"] = datetime.now().isoformat()

    streak_msg = f"🔥 Серия: {user['streak']} {'день' if user['streak'] == 1 else 'дней'}" if user["streak"] > 1 else ""

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🧠 Начать диагностику (10 вопросов)", callback_data="start_quiz")],
        [InlineKeyboardButton("📊 Мой прогресс", callback_data="my_progress")],
        [InlineKeyboardButton("ℹ️ О боте", callback_data="about")],
    ])

    text = (
        f"👋 Привет, *{name}*! Добро пожаловать в *StudyFlow AI*\n\n"
        f"Я — твой персональный ИИ-репетитор по математике.\n\n"
        f"За *10 минут* я:\n"
        f"✅ Определю твои пробелы в знаниях\n"
        f"✅ Покажу, что конкретно нужно повторить\n"
        f"✅ Составлю план на 2 недели\n\n"
        + (f"{streak_msg}\n\n" if streak_msg else "")
        + "Нажми кнопку ниже, чтобы начать 👇"
    )
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=keyboard)

async def btn_about(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    text = (
        "*StudyFlow AI* — персональный ИИ-репетитор\n\n"
        "🎯 *Цель:* помочь школьникам Казахстана и СНГ\n"
        "подготовиться к ЕНТ и олимпиадам\n\n"
        "📚 *Что умеет:*\n"
        "• Диагностика знаний по математике\n"
        "• Персональный план обучения\n"
        "• Объяснение ошибок с примерами\n"
        "• Отслеживание прогресса\n\n"
        "👨‍💻 *Версия:* MVP Demo v0.1\n"
        "🚀 *Startup Lab 2026*"
    )
    await q.edit_message_text(text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("← Назад", callback_data="back_home")]]))

async def btn_progress(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = update.effective_user.id
    user = get_user(uid)

    if not user["completed"]:
        await q.edit_message_text(
            "📊 Ты ещё не прошёл диагностику.\nНажми *Начать диагностику* в главном меню!",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("← Назад", callback_data="back_home")]]))
        return

    analysis = analyze_results(user)
    bar = progress_bar(analysis["pct"])
    weak = ", ".join(t for t, _ in analysis["weak_topics"][:2]) or "нет слабых тем"

    text = (
        f"📊 *Твой прогресс*\n\n"
        f"Последний тест: *{analysis['score']}/{analysis['total']}* ({analysis['pct']}%)\n"
        f"{bar} {analysis['pct']}%\n\n"
        f"Уровень: *{analysis['level']}*\n"
        f"Слабые темы: _{weak}_\n\n"
        f"🔥 Серия активности: *{user['streak']} дней*\n\n"
        f"Пройди тест ещё раз, чтобы отследить улучшение!"
    )
    await q.edit_message_text(text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Пройти тест снова", callback_data="start_quiz")],
            [InlineKeyboardButton("← Назад", callback_data="back_home")],
        ]))

async def btn_start_quiz(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = update.effective_user.id
    user = get_user(uid)

    # Reset quiz state
    user["quiz_index"] = 0
    user["answers"] = []
    user["score"] = 0
    user["wrong_topics"] = []
    user["start_time"] = datetime.now().isoformat()
    user["completed"] = False

    await q.edit_message_text(
        "🧠 *Диагностический тест по математике*\n\n"
        "📌 10 вопросов · ~10 минут · Темы: алгебра, геометрия, тригонометрия\n\n"
        "Отвечай честно — это поможет составить *точный план* именно для тебя.\n\n"
        "Удачи! 💪",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Поехали! 🚀", callback_data="show_question_0")]]))

async def show_question(update: Update, ctx: ContextTypes.DEFAULT_TYPE, q_index: int):
    cq = update.callback_query
    q = QUESTIONS[q_index]
    total = len(QUESTIONS)
    progress = "●" * (q_index + 1) + "○" * (total - q_index - 1)

    diff_emoji = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}
    diff = diff_emoji.get(q["difficulty"], "⚪")

    text = (
        f"*Вопрос {q_index + 1}/{total}*  {progress}\n"
        f"{diff} Тема: _{q['topic']} — {q['subtopic']}_\n\n"
        f"*{q['text']}*"
    )
    await cq.edit_message_text(text, parse_mode="Markdown",
                               reply_markup=build_question_keyboard(q_index))

async def btn_answer(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cq = update.callback_query
    await cq.answer()
    _, q_idx_str, chosen_str = cq.data.split("_")
    q_idx = int(q_idx_str)
    chosen = int(chosen_str)
    q = QUESTIONS[q_idx]
    uid = update.effective_user.id
    user = get_user(uid)

    is_correct = chosen == q["correct"]
    user["answers"].append({"q_index": q_idx, "chosen": chosen, "correct": is_correct})

    if is_correct:
        user["score"] += 1
        feedback = f"✅ *Правильно!*\n\n_{q['explanation']}_"
    else:
        correct_letter = ["A", "B", "C", "D"][q["correct"]]
        correct_text = q["options"][q["correct"]]
        feedback = (
            f"❌ *Неверно.*\n\n"
            f"Правильный ответ: *{correct_letter}. {correct_text}*\n\n"
            f"_{q['explanation']}_"
        )
        user["wrong_topics"].append(q["topic"])

    next_idx = q_idx + 1
    if next_idx < len(QUESTIONS):
        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton(f"Следующий вопрос →", callback_data=f"show_question_{next_idx}")
        ]])
    else:
        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("📊 Посмотреть результат", callback_data="show_result")
        ]])

    await cq.edit_message_text(feedback, parse_mode="Markdown", reply_markup=keyboard)

async def btn_hint(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cq = update.callback_query
    q_idx = int(cq.data.split("_")[1])
    q = QUESTIONS[q_idx]
    await cq.answer(f"💡 {q['hint']}", show_alert=True)

async def btn_show_result(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cq = update.callback_query
    await cq.answer()
    uid = update.effective_user.id
    user = get_user(uid)
    user["completed"] = True

    analysis = analyze_results(user)
    bar = progress_bar(analysis["pct"])

    # Time taken
    elapsed = ""
    if user["start_time"]:
        start = datetime.fromisoformat(user["start_time"])
        mins = int((datetime.now() - start).total_seconds() / 60)
        elapsed = f"⏱ Время: {mins} мин\n"

    weak_lines = "\n".join(
        f"  • _{t}_: {c} {'ошибка' if c == 1 else 'ошибки'}"
        for t, c in analysis["weak_topics"]
    ) or "  Нет слабых тем — отличный результат!"

    text = (
        f"🎯 *Результаты диагностики*\n\n"
        f"Баллы: *{analysis['score']}/{analysis['total']}*\n"
        f"{bar} *{analysis['pct']}%*\n"
        f"Уровень: *{analysis['level']}*\n"
        f"{elapsed}\n"
        f"📌 *Слабые темы:*\n{weak_lines}\n\n"
        f"💬 _{analysis['advice']}_"
    )
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Получить план обучения", callback_data="show_plan")],
        [InlineKeyboardButton("🔍 Разбор ошибок", callback_data="show_mistakes")],
        [InlineKeyboardButton("🏠 Главное меню", callback_data="back_home")],
    ])
    await cq.edit_message_text(text, parse_mode="Markdown", reply_markup=keyboard)

async def btn_show_plan(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cq = update.callback_query
    await cq.answer()
    uid = update.effective_user.id
    user = get_user(uid)
    analysis = analyze_results(user)
    plan = build_study_plan(analysis)

    text = (
        f"🗓 *Твой персональный план*\n\n"
        f"На основе твоих ошибок я подготовил план специально для тебя:\n\n"
        + plan +
        f"\n\n💡 _Совет: занимайся каждый день по 30–45 минут. Постоянство важнее интенсивности!_"
    )
    await cq.edit_message_text(text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Пройти тест снова", callback_data="start_quiz")],
            [InlineKeyboardButton("🏠 Главное меню", callback_data="back_home")],
        ]))

async def btn_show_mistakes(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cq = update.callback_query
    await cq.answer()
    uid = update.effective_user.id
    user = get_user(uid)

    wrong = [a for a in user["answers"] if not a["correct"]]
    if not wrong:
        await cq.edit_message_text(
            "🎉 *Нет ошибок!* Ты ответил правильно на все вопросы!\n\nОтличная работа 💪",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("← Назад", callback_data="show_result")]]))
        return

    lines = ["🔍 *Разбор ошибок:*\n"]
    for a in wrong:
        q = QUESTIONS[a["q_index"]]
        your = q["options"][a["chosen"]]
        correct = q["options"][q["correct"]]
        lines.append(
            f"*Q{a['q_index']+1}. {q['subtopic']}*\n"
            f"Твой ответ: ~~{your}~~\n"
            f"Правильно: *{correct}*\n"
            f"_{q['explanation']}_\n"
        )

    await cq.edit_message_text("\n".join(lines), parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📅 План обучения", callback_data="show_plan")],
            [InlineKeyboardButton("← Назад", callback_data="show_result")],
        ]))

async def btn_back_home(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cq = update.callback_query
    await cq.answer()
    name = update.effective_user.first_name or "ученик"
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🧠 Начать диагностику (10 вопросов)", callback_data="start_quiz")],
        [InlineKeyboardButton("📊 Мой прогресс", callback_data="my_progress")],
        [InlineKeyboardButton("ℹ️ О боте", callback_data="about")],
    ])
    await cq.edit_message_text(
        f"👋 Привет, *{name}*! Добро пожаловать в *StudyFlow AI*\n\n"
        "Нажми кнопку ниже, чтобы начать 👇",
        parse_mode="Markdown", reply_markup=keyboard)

async def universal_btn(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cq = update.callback_query
    data = cq.data

    if data == "start_quiz":
        await btn_start_quiz(update, ctx)
    elif data == "my_progress":
        await btn_progress(update, ctx)
    elif data == "about":
        await btn_about(update, ctx)
    elif data == "back_home":
        await btn_back_home(update, ctx)
    elif data == "show_result":
        await btn_show_result(update, ctx)
    elif data == "show_plan":
        await btn_show_plan(update, ctx)
    elif data == "show_mistakes":
        await btn_show_mistakes(update, ctx)
    elif data.startswith("show_question_"):
        idx = int(data.split("_")[-1])
        await show_question(update, ctx, idx)
    elif data.startswith("ans_"):
        await btn_answer(update, ctx)
    elif data.startswith("hint_"):
        await btn_hint(update, ctx)
    else:
        await cq.answer("Неизвестная команда")

async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "*Команды StudyFlow AI:*\n\n"
        "/start — Главное меню\n"
        "/help — Помощь\n\n"
        "Просто нажимай кнопки в чате — всё интуитивно! 😊",
        parse_mode="Markdown"
    )

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        print("❌ Установи переменную окружения BOT_TOKEN")
        print("   Пример: BOT_TOKEN=123456:ABC... python bot.py")
        return

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CallbackQueryHandler(universal_btn))

    print("✅ StudyFlow AI Bot запущен!")
    print("   Открой Telegram и напиши боту /start")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
