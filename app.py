import os
import sqlite3
from flask import Flask, g, redirect, render_template, request, url_for

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, 'game_shop.db')

app = Flask(__name__)


def get_db():
    if 'db' not in g:
        connection = sqlite3.connect(DATABASE_PATH)
        connection.row_factory = sqlite3.Row
        g.db = connection
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


@app.route('/')
def home():
    db = get_db()
    games = db.execute(
        'SELECT g.game_id, g.title, g.price, g.release_year, g.stock, c.name AS category_name '
        'FROM Games g JOIN Categories c ON g.category_id = c.category_id '
        'ORDER BY g.game_id DESC'
    ).fetchall()
    categories = db.execute('SELECT * FROM Categories ORDER BY category_id').fetchall()
    return render_template('index.html', view='home', games=games, categories=categories)


@app.route('/categories/new', methods=['GET', 'POST'])
def create_category():
    db = get_db()
    if request.method == 'POST':
        name = request.form['name'].strip()
        description = request.form['description'].strip()
        if name:
            db.execute('INSERT INTO Categories (name, description) VALUES (?, ?)', (name, description))
            db.commit()
            return redirect(url_for('home'))
    return render_template('index.html', view='category_form', category=None)


@app.route('/categories/edit/<int:category_id>', methods=['GET', 'POST'])
def edit_category(category_id):
    db = get_db()
    category = db.execute('SELECT * FROM Categories WHERE category_id = ?', (category_id,)).fetchone()
    if not category:
        return redirect(url_for('home'))
    if request.method == 'POST':
        name = request.form['name'].strip()
        description = request.form['description'].strip()
        if name:
            db.execute('UPDATE Categories SET name = ?, description = ? WHERE category_id = ?', (name, description, category_id))
            db.commit()
            return redirect(url_for('home'))
    return render_template('index.html', view='category_form', category=category)


@app.route('/categories/delete/<int:category_id>', methods=['POST'])
def delete_category(category_id):
    db = get_db()
    db.execute('DELETE FROM Categories WHERE category_id = ?', (category_id,))
    db.commit()
    return redirect(url_for('home'))


@app.route('/games/new', methods=['GET', 'POST'])
def create_game():
    db = get_db()
    categories = db.execute('SELECT * FROM Categories ORDER BY name').fetchall()
    if request.method == 'POST':
        title = request.form['title'].strip()
        category_id = request.form.get('category_id')
        price = request.form.get('price', '0').strip()
        release_year = request.form.get('release_year', '').strip()
        stock = request.form.get('stock', '0').strip()
        developer_id = request.form.get('developer_id', 1)
        if title and category_id:
            db.execute(
                'INSERT INTO Games (title, category_id, developer_id, price, release_year, stock) VALUES (?, ?, ?, ?, ?, ?)',
                (title, category_id, developer_id, float(price or 0), int(release_year or 0) if release_year else None, int(stock or 0))
            )
            db.commit()
            return redirect(url_for('home'))
    return render_template('index.html', view='game_form', game=None, categories=categories)


@app.route('/games/edit/<int:game_id>', methods=['GET', 'POST'])
def edit_game(game_id):
    db = get_db()
    game = db.execute('SELECT * FROM Games WHERE game_id = ?', (game_id,)).fetchone()
    categories = db.execute('SELECT * FROM Categories ORDER BY name').fetchall()
    if not game:
        return redirect(url_for('home'))
    if request.method == 'POST':
        title = request.form['title'].strip()
        category_id = request.form.get('category_id')
        price = request.form.get('price', '0').strip()
        release_year = request.form.get('release_year', '').strip()
        stock = request.form.get('stock', '0').strip()
        if title and category_id:
            db.execute(
                'UPDATE Games SET title = ?, category_id = ?, price = ?, release_year = ?, stock = ? WHERE game_id = ?',
                (title, category_id, float(price or 0), int(release_year or 0) if release_year else None, int(stock or 0), game_id)
            )
            db.commit()
            return redirect(url_for('home'))
    return render_template('index.html', view='game_form', game=game, categories=categories)


@app.route('/games/delete/<int:game_id>', methods=['POST'])
def delete_game(game_id):
    db = get_db()
    db.execute('DELETE FROM Games WHERE game_id = ?', (game_id,))
    db.commit()
    return redirect(url_for('home'))


@app.route('/customers')
def customers():
    db = get_db()
    customers = db.execute('SELECT * FROM Customers ORDER BY customer_id DESC').fetchall()
    return render_template('index.html', view='customers', customers=customers)


@app.route('/customers/<int:customer_id>')
def customer_detail(customer_id):
    db = get_db()
    customer = db.execute('SELECT * FROM Customers WHERE customer_id = ?', (customer_id,)).fetchone()
    if not customer:
        return redirect(url_for('customers'))
    orders = db.execute(
        'SELECT o.order_id, o.order_date, o.quantity, o.total_price, g.title AS game_title '
        'FROM Orders o JOIN Games g ON o.game_id = g.game_id '
        'WHERE o.customer_id = ? ORDER BY o.order_date DESC',
        (customer_id,)
    ).fetchall()
    return render_template('index.html', view='customer_detail', customer=customer, orders=orders)


@app.route('/developers')
def developers():
    db = get_db()
    developers = db.execute('SELECT * FROM Developers ORDER BY developer_id DESC').fetchall()
    return render_template('index.html', view='developers', developers=developers)


@app.route('/developers/<int:developer_id>')
def developer_detail(developer_id):
    db = get_db()
    developer = db.execute('SELECT * FROM Developers WHERE developer_id = ?', (developer_id,)).fetchone()
    if not developer:
        return redirect(url_for('developers'))
    games = db.execute('SELECT * FROM Games WHERE developer_id = ? ORDER BY title', (developer_id,)).fetchall()
    return render_template('index.html', view='developer_detail', developer=developer, games=games)


@app.route('/orders')
def orders():
    db = get_db()
    orders = db.execute(
        'SELECT o.order_id, o.order_date, o.quantity, o.total_price, c.first_name, c.last_name, g.title AS game_title '
        'FROM Orders o '
        'JOIN Customers c ON o.customer_id = c.customer_id '
        'JOIN Games g ON o.game_id = g.game_id '
        'ORDER BY o.order_date DESC'
    ).fetchall()
    return render_template('index.html', view='orders', orders=orders)


@app.route('/orders/<int:order_id>')
def order_detail(order_id):
    db = get_db()
    order = db.execute(
        'SELECT o.order_id, o.order_date, o.quantity, o.total_price, '
        'c.first_name, c.last_name, c.email, c.phone, g.title AS game_title '
        'FROM Orders o '
        'JOIN Customers c ON o.customer_id = c.customer_id '
        'JOIN Games g ON o.game_id = g.game_id '
        'WHERE o.order_id = ?',
        (order_id,)
    ).fetchone()
    if not order:
        return redirect(url_for('orders'))
    return render_template('index.html', view='order_detail', order=order)


if __name__ == '__main__':
    app.run(debug=True)
