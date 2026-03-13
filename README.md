# StudyFlow AI — Telegram Bot MVP

Персональный ИИ-репетитор по математике для подготовки к ЕНТ.

## Быстрый старт

### 1. Получи токен бота
Напиши [@BotFather](https://t.me/BotFather) в Telegram:
```
/newbot
```
Скопируй токен вида `123456789:ABCdef...`

### 2. Установи зависимости
```bash
pip install -r requirements.txt
```

### 3. Запусти бота
```bash
# Mac/Linux
BOT_TOKEN=твой_токен python bot.py

# Windows
set BOT_TOKEN=твой_токен
python bot.py
```

### 4. Открой бота в Telegram и напиши `/start`

---

## Что умеет MVP

| Функция | Статус |
|---|---|
| Диагностический тест (10 вопросов) | ✅ |
| Анализ слабых тем | ✅ |
| Персональный план на 2 недели | ✅ |
| Разбор ошибок с объяснениями | ✅ |
| Подсказки к вопросам | ✅ |
| Счётчик серии активности (streak) | ✅ |
| Отслеживание прогресса | ✅ |

## Структура кода

```
bot.py
├── QUESTIONS[]       — банк из 10 задач по математике
├── analyze_results() — анализ пробелов по темам  
├── build_study_plan()— генерация персонального плана
└── handlers          — cmd_start, btn_answer, show_result, ...
```

## Как добавить реальный ИИ (следующий шаг)

Замени функцию `build_study_plan()` на вызов Anthropic API:

```python
import anthropic

client = anthropic.Anthropic(api_key="sk-ant-...")

def ai_study_plan(weak_topics: list[str]) -> str:
    msg = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1000,
        messages=[{
            "role": "user",
            "content": f"Составь план обучения для ученика со слабыми темами: {weak_topics}. На русском языке, конкретно и кратко."
        }]
    )
    return msg.content[0].text
```
