# SolAgent

Python-проект на FastAPI для работы с доменами (базами знаний).

## Запуск

```bash
# Создаём виртуальное окружение
python3 -m venv .venv
source .venv/bin/activate

# Устанавливаем зависимости
pip install -r requirements.txt

# Копируем файл настроек
cp .env.example .env

# Запускаем сервер
uvicorn app.main:app --reload
```

Сервер откроется на `http://0.0.0.0:8000`
