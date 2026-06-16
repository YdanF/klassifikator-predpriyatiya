from flask import Flask, render_template, request, redirect, url_for, flash
import pymysql
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'supersecretkey'

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '268268',
    'database': 'klassifikator_predpriyatiya',
    'charset': 'utf8mb4'
}

def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

# ==================== ГЛАВНАЯ СТРАНИЦА ====================
@app.route('/')
def index():
    search = request.args.get('search', '')
    region = request.args.get('region', '')

    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    query = "SELECT * FROM Predpriyatiya WHERE 1=1"
    params = []

    if search:
        query += " AND nazvanie LIKE %s"
        params.append(f"%{search}%")

    if region:
        query += " AND region LIKE %s"
        params.append(f"%{region}%")

    query += " ORDER BY id DESC"
    cursor.execute(query, params)
    enterprises = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('index.html', enterprises=enterprises, search=search, region=region)

# ==================== ДОБАВЛЕНИЕ + ЗАПИСЬ В ЖУРНАЛ ====================
@app.route('/add', methods=['GET', 'POST'])
def add_enterprise():
    if request.method == 'POST':
        nazvanie = request.form['nazvanie']
        inn = request.form['inn']
        okved = request.form['okved']
        region = request.form['region']

        conn = get_db_connection()
        cursor = conn.cursor()

        # Добавляем предприятие
        cursor.execute("""
            INSERT INTO Predpriyatiya (nazvanie, inn, okved, region) 
            VALUES (%s, %s, %s, %s)
        """, (nazvanie, inn, okved, region))
        pred_id = cursor.lastrowid

        # Записываем в журнал (сохраняем название)
        cursor.execute("""
            INSERT INTO Journal (pred_id, pred_nazvanie, user_id, action, data) 
            VALUES (%s, %s, %s, %s, %s)
        """, (pred_id, nazvanie, 1, 'Добавлено новое предприятие', datetime.now()))

        conn.commit()
        cursor.close()
        conn.close()
        flash('Предприятие успешно добавлено!', 'success')
        return redirect(url_for('index'))

    return render_template('add.html')

# ==================== РЕДАКТИРОВАНИЕ + ЗАПИСЬ В ЖУРНАЛ ====================
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_enterprise(id):
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    if request.method == 'POST':
        nazvanie = request.form['nazvanie']
        inn = request.form['inn']
        okved = request.form['okved']
        region = request.form['region']

        cursor.execute("""
            UPDATE Predpriyatiya 
            SET nazvanie=%s, inn=%s, okved=%s, region=%s 
            WHERE id=%s
        """, (nazvanie, inn, okved, region, id))

        # Записываем в журнал (сохраняем название)
        cursor.execute("""
            INSERT INTO Journal (pred_id, pred_nazvanie, user_id, action, data) 
            VALUES (%s, %s, %s, %s, %s)
        """, (id, nazvanie, 1, 'Изменены данные предприятия', datetime.now()))

        conn.commit()
        cursor.close()
        conn.close()
        flash('Предприятие успешно обновлено!', 'success')
        return redirect(url_for('index'))

    cursor.execute("SELECT * FROM Predpriyatiya WHERE id = %s", (id,))
    enterprise = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('edit.html', enterprise=enterprise)

# ==================== УДАЛЕНИЕ ПРЕДПРИЯТИЯ ====================
@app.route('/delete/<int:id>')
def delete_enterprise(id):
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    # Получаем название предприятия перед удалением
    cursor.execute("SELECT nazvanie FROM Predpriyatiya WHERE id = %s", (id,))
    enterprise = cursor.fetchone()

    if enterprise:
        # Записываем действие в журнал (сохраняем название)
        cursor.execute("""
            INSERT INTO Journal (pred_id, pred_nazvanie, user_id, action, data) 
            VALUES (%s, %s, %s, %s, %s)
        """, (id, enterprise['nazvanie'], 1, 'Удалено предприятие', datetime.now()))

        # Удаляем предприятие
        cursor.execute("DELETE FROM Predpriyatiya WHERE id = %s", (id,))

    conn.commit()
    cursor.close()
    conn.close()
    flash('Предприятие успешно удалено!', 'success')
    return redirect(url_for('index'))

# ==================== ЖУРНАЛ ИЗМЕНЕНИЙ ====================
@app.route('/journal')
def journal():
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute("""
        SELECT j.*, u.fio as user_fio 
        FROM Journal j
        LEFT JOIN Users u ON j.user_id = u.id
        ORDER BY j.data DESC
    """)
    journal_entries = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('journal.html', journal_entries=journal_entries)

# ==================== СТАТИСТИКА ====================
@app.route('/statistics')
def statistics():
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    # Общее количество предприятий
    cursor.execute("SELECT COUNT(*) as total FROM Predpriyatiya")
    total = cursor.fetchone()['total']

    # Количество предприятий по регионам
    cursor.execute("""
        SELECT region, COUNT(*) as count 
        FROM Predpriyatiya 
        GROUP BY region 
        ORDER BY count DESC
    """)
    by_region = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('statistics.html', total=total, by_region=by_region)

if __name__ == '__main__':
    app.run(debug=True)