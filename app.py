from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Change this to a strong secret key!
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


# ---------------- User Model ----------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# ---------------- Event Model ----------------
class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text, nullable=False)


# ---------------- Login Manager ----------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------------- Context Processor ----------------
@app.context_processor
def inject_now():
    return {'current_year': datetime.now().year}


# ---------------- Routes ----------------
@app.route('/')
def index():
    events = Event.query.order_by(Event.date).all()
    return render_template('index.html', events=events)


@app.route('/view')
def view_events():
    """Page to view all events with filter option."""
    filter_option = request.args.get('filter', 'all')  # get filter from URL query, default 'all'
    today = datetime.today().date()

    if filter_option == 'upcoming':
        events = Event.query.filter(Event.date >= today).order_by(Event.date).all()
    elif filter_option == 'past':
        events = Event.query.filter(Event.date < today).order_by(Event.date).all()
    else:
        events = Event.query.order_by(Event.date).all()

    return render_template('view.html', events=events, selected_filter=filter_option)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        confirm = request.form['confirm']

        if not username or not password or not confirm:
            flash('Please fill in all fields.', 'error')
            return redirect(url_for('register'))

        if password != confirm:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('register'))

        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'error')
            return redirect(url_for('register'))

        new_user = User(username=username)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully.', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'error')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


@app.route('/add', methods=['POST'])
@login_required
def add_event():
    title = request.form['title']
    date_str = request.form['date']
    description = request.form['description']

    try:
        date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        flash('Invalid date format.', 'error')
        return redirect(url_for('index'))

    new_event = Event(title=title, date=date, description=description)
    db.session.add(new_event)
    db.session.commit()
    flash('Event added successfully.', 'success')
    return redirect(url_for('index'))


@app.route('/edit/<int:event_id>')
@login_required
def edit_event(event_id):
    event = Event.query.get_or_404(event_id)
    return render_template('edit.html', event=event)


@app.route('/update/<int:event_id>', methods=['POST'])
@login_required
def update_event(event_id):
    event = Event.query.get_or_404(event_id)
    title = request.form['title']
    date_str = request.form['date']
    description = request.form['description']

    try:
        date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        flash('Invalid date format.', 'error')
        return redirect(url_for('edit_event', event_id=event_id))

    event.title = title
    event.date = date
    event.description = description
    db.session.commit()
    flash('Event updated successfully.', 'success')
    return redirect(url_for('index'))


@app.route('/delete/<int:event_id>')
@login_required
def delete_event(event_id):
    event = Event.query.get_or_404(event_id)
    db.session.delete(event)
    db.session.commit()
    flash('Event deleted successfully.', 'info')
    return redirect(url_for('index'))


# ---------------- Main ----------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Create DB tables if they don't exist
    app.run(debug=True)
