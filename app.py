from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import pandas as pd
from sklearn.linear_model import LinearRegression
import sqlite3, os, random, datetime

app = Flask(__name__)
app.secret_key = "supersecretkey"  # for session

DB_NAME = "habit_ai.db"

# ---------- DATABASE SETUP ----------
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users(
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE,
                        password TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS habits(
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        date TEXT,
                        sleep REAL, study REAL, screen REAL, water REAL, exercise REAL, productivity REAL,
                        FOREIGN KEY (user_id) REFERENCES users(id))''')
    conn.close()

init_db()

# ---------- HOME ROUTE ----------
@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('index.html', username=session['username'])

# ---------- REGISTER ----------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        try:
            with sqlite3.connect(DB_NAME) as conn:
                c = conn.cursor()
                c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
                conn.commit()
            return redirect(url_for('login'))
        except:
            return render_template('register.html', error="Username already exists!")
    return render_template('register.html')

# ---------- LOGIN ----------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("SELECT id FROM users WHERE username=? AND password=?", (username, password))
            user = c.fetchone()
        if user:
            session['user_id'] = user[0]
            session['username'] = username
            return redirect(url_for('home'))
        else:
            return render_template('login.html', error="Invalid username or password!")
    return render_template('login.html')

# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ---------- PREDICTION ----------
@app.route('/predict', methods=['POST'])
def predict():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    sleep = float(request.form['sleep'])
    study = float(request.form['study'])
    screen = float(request.form['screen'])
    water = float(request.form['water'])
    exercise = float(request.form['exercise'])
    today = str(datetime.date.today())

    # Fetch user data
    with sqlite3.connect(DB_NAME) as conn:
        df = pd.read_sql_query(f"SELECT * FROM habits WHERE user_id={user_id}", conn)

    if df.shape[0] >= 5:
        X = df[['sleep','study','screen','water','exercise']]
        y = df['productivity']
        model = LinearRegression()
        model.fit(X, y)
        prediction = model.predict([[sleep, study, screen, water, exercise]])[0]
    else:
        prediction = (sleep*10 + study*12 + exercise*2 + water*5 - screen*4) / 2

    # Insert record
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("INSERT INTO habits (user_id, date, sleep, study, screen, water, exercise, productivity) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                     (user_id, today, sleep, study, screen, water, exercise, prediction))
        conn.commit()

    # Compute tomorrow prediction
    df = pd.read_sql_query(f"SELECT * FROM habits WHERE user_id={user_id} ORDER BY id DESC LIMIT 7", conn)
    avg = df[['sleep','study','screen','water','exercise']].mean()
    if df.shape[0] >= 5:
        tomorrow_pred = model.predict([avg])[0]
    else:
        tomorrow_pred = (avg['sleep']*10 + avg['study']*12 + avg['exercise']*2 + avg['water']*5 - avg['screen']*4) / 2

    days = df['date'].tolist()[::-1]
    scores = df['productivity'].tolist()[::-1]

    tips = {
        'sleep': ["Better sleep = better focus!", "Try sleeping earlier!"],
        'study': ["Study smarter, not longer!", "Use Pomodoro technique!"],
        'screen': ["Take screen breaks!", "Reduce screen time to boost focus!"],
        'water': ["Stay hydrated 💧", "Drink 2L+ water daily!"],
        'exercise': ["Move daily 💪", "Stretch or walk 15 mins!"]
    }
    suggestions = []
    if sleep < 6: suggestions.append(random.choice(tips['sleep']))
    if study < 3: suggestions.append(random.choice(tips['study']))
    if screen > 5: suggestions.append(random.choice(tips['screen']))
    if water < 4: suggestions.append(random.choice(tips['water']))
    if exercise < 15: suggestions.append(random.choice(tips['exercise']))
    if not suggestions: suggestions.append("You’re doing great! Keep it up 🔥")

    return render_template('result.html',
        username=session['username'],
        score=round(prediction,2),
        tomorrow=round(tomorrow_pred,2),
        suggestions=suggestions,
        days=days,
        scores=scores
    )

# ---------- DASHBOARD ----------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']

    with sqlite3.connect(DB_NAME) as conn:
        df = pd.read_sql_query(f"SELECT * FROM habits WHERE user_id={user_id}", conn)
    if df.shape[0] < 3:
        return render_template('dashboard.html', message="Not enough data yet!")

    week_df = df.tail(7)
    metrics = {
        'Sleep Hours': round(week_df['sleep'].mean(),2),
        'Study Hours': round(week_df['study'].mean(),2),
        'Screen Time': round(week_df['screen'].mean(),2),
        'Water Intake': round(week_df['water'].mean(),2),
        'Exercise': round(week_df['exercise'].mean(),2),
        'Productivity': round(week_df['productivity'].mean(),2)
    }
    return render_template('dashboard.html',
        labels=list(metrics.keys()),
        values=list(metrics.values()),
        avg=metrics['Productivity'],
        username=session['username']
    )

# ---------- CHATBOT ----------
@app.route('/chat', methods=['POST'])
def chat():
    user_message = request.json['message'].lower()
    responses = {
        "hello": "Hi there 👋! I'm your Habit Coach.",
        "sleep": "Sleep well tonight 😴 — 7-8 hours recommended.",
        "study": "Focus on consistency 📚, not cramming.",
        "screen": "Take a 10-min break every hour from screens.",
        "exercise": "A short workout can boost your mood 💪",
        "water": "Drink more water! Hydration is key 💧",
        "bye": "Goodbye! Stay healthy ❤️"
    }
    for key in responses:
        if key in user_message:
            return jsonify({"reply": responses[key]})
    return jsonify({"reply": "Tell me more about your day 😊"})

if __name__ == '__main__':
    app.run(debug=True)
