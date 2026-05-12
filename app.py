import os
import time
from flask import Flask, session, jsonify
from flask_caching import Cache
from flask_session import Session
import redis
from dotenv import load_dotenv


# Загрузка настроек из .env
# load_dotenv()

app = Flask(__name__)

# Обязательный ключ для подписи сессионных cookies
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'Здесь мог быть ваш секретный ключ')

# URL Redis (поддерживает auth, db, ssl) - должен быть поднят сервер
REDIS_URL = os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0')

# =======================================================================================
# 1. КЭШИРОВАНИЕ (Flask-Caching)
# ───────────────────────────────────────────────────────────────────────────────────────
app.config['CACHE_TYPE'] = 'RedisCache'
app.config['CACHE_REDIS_URL'] = REDIS_URL
app.config['CACHE_DEFAULT_TIMEOUT'] = 300  # 5 минут по умолчанию
cache = Cache(app)
# =======================================================================================

# =======================================================================================
# 2. СЕССИИ (Flask-Session)
# ───────────────────────────────────────────────────────────────────────────────────────
app.config['SESSION_TYPE'] = 'redis'
app.config['SESSION_PERMANENT'] = False      # Сессия живёт, пока браузер открыт
app.config['SESSION_REDIS'] = redis.from_url(REDIS_URL)
Session(app)

# =======================================================================================
# МАРШРУТЫ (вьюхи)
# ───────────────────────────────────────────────────────────────────────────────────────
@app.route('/api/heavy-data')
@cache.cached(timeout=60, query_string=True)  # Кэш на 60 сек, учитывает ?param=value
def heavy_data():
    # Симуляция медленного запроса к БД или внешнему API
    time.sleep(2)  # Имитация задержки
    return jsonify({
        "data": "Результат тяжелой обработки",
        "generated_at": time.time(),
        "source": "DB/API"
    })

@app.route('/api/clear-cache')
def clear_cache():
    # Полная очистка кэша Flask-Caching
    cache.clear()
    return jsonify({"message": "Кэш очищен"}), 200

@app.route('/session/login')
def login():
    # Создание сессии (данные уйдут в Redis)
    session['user_id'] = 101
    session['username'] = 'alex'
    session['role'] = 'admin'
    session['login_ts'] = time.time()
    return jsonify({"message": "Авторизация успешна", "user": session['username']})

@app.route('/session/profile')
def profile():
    # Чтение сессии. Если нет cookie -> 401
    if 'user_id' not in session:
        return jsonify({"error": "Не авторизован"}), 401
    
    return jsonify({
        "user_id": session['user_id'],
        "username": session['username'],
        "role": session['role'],
        "session_stored_in": "Redis"
    })

@app.route('/session/logout')
def logout():
    # Удаление сессии из Redis и очистка cookie
    session.clear()
    return jsonify({"message": "Выход выполнен"}), 200

@app.route('/health')
def health():
    try:
        redis_conn = redis.from_url(REDIS_URL)
        redis_conn.ping()
        return jsonify({
            "status": "ok",
            "redis": "connected",
            "cache_engine": "flask-caching",
            "session_engine": "flask-session"
        })
    except Exception as e:
        return jsonify({"status": "error", "detail": str(e)}), 500
# =======================================================================================


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)