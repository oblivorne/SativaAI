# 📦 Sativa Telegram Bot

> **Проект:** Асинхронный Telegram-бот для анализа канабисовых штаммов, управления подписками и балансом, с интеграцией OpenAI и поддержкой PostgreSQL.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![aiogram](https://img.shields.io/badge/aiogram-3.x-orange.svg)](https://aiogram.dev)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-green.svg)](https://sqlalchemy.org)
[![Docker](https://img.shields.io/badge/Docker-поддерживается-blue.svg)](https://docker.com)
[![License](https://img.shields.io/badge/Лицензия-Apache%202.0-yellow.svg)](LICENSE)

---

## 🎯 Обзор проекта

Sativa Telegram Bot — это асинхронный бот, предназначенный для предоставления информации о канабисовых штаммах, управления премиум-подписками, обработки запросов на пополнение баланса и администрирования. Бот интегрируется с OpenAI для анализа штаммов, использует PostgreSQL для хранения данных пользователей и поддерживает асинхронную архитектуру для высокой производительности. Разработан в соответствии с тайским законодательством о канабисе (Thailand Cannabis Act 2022).

Проект ориентирован на **надежность, безопасность и масштабируемость**, с акцентом на обработку ошибок, оптимизацию производительности и удобство использования.

---

## 📈 Основные возможности

- Анализ канабисовых штаммов с использованием данных из `strain_data.py` и OpenAI
- Управление премиум-подписками (7, 30, 90 дней) с функцией оплаты
- Обработка запросов на пополнение баланса с уведомлениями для админов
- Ограничение фотоанализа (1 для стандартных, 4 для премиум-пользователей)
- Асинхронное взаимодействие с Telegram API и базой данных
- Обработка запросов естественного языка с помощью `pymorphy2` и `thefuzz`
- Логирование ошибок через встроенный модуль `logging`
- Контейнеризация с Docker и конфигурация через `.env`

---

## 🏗️ Структура репозитория

```
sativa-telegram-bot/
├── .env                      # Конфигурация окружения (не включена)
├── .vscode/                 # VSCode ayarları
│   ├── settings.json        # VSCode yapılandırma dosyası
├── utils/                   # Yardımcı modüller
│   ├── __init__.py          # Paket başlatma dosyası
│   ├── strain_utils.py      # Strain adı çıkarma ve temizleme
│   ├── data_fetcher.py      # Harici kaynaklardan veri çekme
├── bot.py                    # Основная логика бота
├── menu_handlers.py          # Обработчики меню
├── premium.py                # Управление премиум-подписками
├── strain_data.py            # Данные о канабисовых штаммах
├── balance_request.py        # Обработка запросов на пополнение баланса
├── global_manager.py         # Управление глобальным состоянием
├── admin.py                  # Админ-функционал
├── photo_limit.py            # Ограничения на фотоанализ
├── config.py                 # Конфигурация бота
├── requirements.txt          # Зависимости Python
├── Dockerfile                # Конфигурация Docker
├── docker-compose.yml        # Docker Compose для продакшена
├── README.md                 # Этот файл
└── LICENSE                   # Файл лицензии
```

---

## 🚀 Быстрый старт

### Требования

- Python 3.10+
- PostgreSQL
- Telegram Bot Token
- OpenAI API Key
- Docker (опционально)

### Установка

1. Клонировать репозиторий:

```bash
git clone <repository_url>
cd sativa-telegram-bot
```

2. Установить зависимости:

```bash
pip install -r requirements.txt
```

3. Настроить переменные окружения:

```bash
cp .env.example .env
# Указать TELEGRAM_BOT_TOKEN, DATABASE_URL, OPENAI_API_KEY
```

4. Запуск бота локально:

```bash
python bot.py
```

5. Или с Docker:

```bash
docker-compose build --no-cache
docker-compose up -d
```

---

## 🔧 Конфигурация `.env`

```env
TELEGRAM_BOT_TOKEN=ваш_токен_бота
DATABASE_URL=postgresql+asyncpg://user:password@localhost/db
OPENAI_API_KEY=ваш_ключ_openai
BOT_OWNER_ID=ваш_id
WARN_GROUP_ID=
```

---

## 🧪 Тестирование

```bash
pytest tests/
pytest --cov=. tests/
```

**Примечание**: Добавьте файлы тестов в директорию `tests/` для модульного и интеграционного тестирования с использованием `pytest` и `pytest-asyncio`.

---

## 🔒 Безопасность

- Хранение конфиденциальных данных в `.env`
- Валидация ввода через SQLAlchemy и Pydantic
- Защита от SQL-инъекций
- Ограничение скорости запросов через `global_manager.py`
- Поддержка Unicode для эмодзи и текста
- Соблюдение Thailand Cannabis Act 2022

---

## 📄 Лицензия

Apache License 2.0 — см. [LICENSE](LICENSE)

---

## 🙏 Благодарности

- Сообщество aiogram за асинхронный фреймворк
- SQLAlchemy за надежную ORM
- OpenAI за интеграцию ИИ-анализа

---
