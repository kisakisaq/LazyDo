from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
import requests
import random

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///lazy_final.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

YANDEX_API_KEY = "fa0f11a5-fd86-48c2-b07f-ef6e45a933a8"

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    difficulty = db.Column(db.Integer, default=1)
    is_done = db.Column(db.Boolean, default=False)

class UserStats(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    energy = db.Column(db.Integer, default=100)
    zen_points = db.Column(db.Integer, default=0)
    level = db.Column(db.Integer, default=1)
    city = db.Column(db.String(100), default="Москва")
    lat = db.Column(db.Float, default=55.75)
    lon = db.Column(db.Float, default=37.62)

with app.app_context():
    db.create_all()
    if not UserStats.query.first():
        db.session.add(UserStats())
        db.session.commit()

def get_weather(stats):
    try:
        url = f"https://api.weather.yandex.ru/v2/informers?lat={stats.lat}&lon={stats.lon}"
        headers = {"X-Yandex-API-Key": YANDEX_API_KEY}
        response = requests.get(url, headers=headers, timeout=5)
        data = response.json()
        temp = data['fact']['temp']
        condition = data['fact']['condition']
        tips = {
            "rain": "Идет дождь. Возьми зонт или лучше сиди дома.",
            "snow": "Снег кружится... Одевайся тепло, ленивец.",
            "clear": "На улице солнце! Идеально, чтобы полежать в парке.",
            "cloudy": "Пасмурно. Хороший день, чтобы ничего не делать.",
            "overcast": "Всё серое. Идеальный камуфляж для дивана.",
            "drizzle": "Моросит. Противно, но не смертельно.",
            "thunderstorm": "Гроза! Выключай комп и ложись спать."
        }
        tip = tips.get(condition, "Просто погода. Делай что хочешь.")
        return {"temp": temp, "tip": tip, "city": stats.city}
    except:
        return {"temp": "?", "tip": "Не удалось узнать погоду.", "city": stats.city}

@app.route('/')
def index():
    stats = UserStats.query.first()
    active_tasks = Task.query.filter_by(is_done=False).all()
    weather = get_weather(stats)
    ranks = [
        {"lvl": 1, "title": "Сонный коала", "min_zen": 0},
        {"lvl": 2, "title": "Диванный критик", "min_zen": 150},
        {"lvl": 3, "title": "Мастер горизонтали", "min_zen": 400},
        {"lvl": 4, "title": "Амбассадор пледа", "min_zen": 800},
        {"lvl": 5, "title": "Легендарное ничто", "min_zen": 1500},
    ]
    current_rank = ranks[0]
    for r in ranks:
        if stats.zen_points >= r["min_zen"]:
            current_rank = r
            stats.level = r['lvl']
    db.session.commit()
    return render_template('index.html', tasks=active_tasks, stats=stats, rank=current_rank, all_ranks=ranks, weather=weather)

@app.route('/set_city', methods=['POST'])
def set_city():
    new_city = request.form.get('city_name')
    if new_city:
        try:
            geo_url = f"https://nominatim.openstreetmap.org/search?q={new_city}&format=json&limit=1"
            headers = {'User-Agent': 'LazyDoApp/1.0'}
            geo_resp = requests.get(geo_url, headers=headers).json()
            if geo_resp:
                stats = UserStats.query.first()
                stats.city = new_city
                stats.lat = float(geo_resp[0]['lat'])
                stats.lon = float(geo_resp[0]['lon'])
                db.session.commit()
        except:
            pass
    return redirect(url_for('index'))

@app.route('/add', methods=['POST'])
def add():
    stats = UserStats.query.first()
    title = request.form.get('title')
    diff = int(request.form.get('difficulty', 1))
    costs = {1: 10, 2: 30, 3: 60}
    cost = costs.get(diff, 10)
    if stats.energy >= cost:
        db.session.add(Task(title=title, difficulty=diff))
        stats.energy -= cost
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/done/<int:task_id>')
def done(task_id):
    task = Task.query.get(task_id)
    stats = UserStats.query.first()
    if task:
        stats.zen_points += task.difficulty * 50
        db.session.delete(task)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/rest')
def rest():
    stats = UserStats.query.first()
    stats.energy = min(100, stats.energy + 20)
    db.session.commit()
    return render_template('nap.html', duration=60, mode="сон")

@app.route('/air')
def air():
    stats = UserStats.query.first()
    stats.energy = min(100, stats.energy + 50)
    db.session.commit()
    return render_template('nap.html', duration=120, mode="прогулка")

if __name__ == '__main__':
    app.run(debug=True)