from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# ---------------------- CONFIGURACIÓN ----------------------
app = Flask(__name__)
app.config['SECRET_KEY'] = 'tu_clave_secreta'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# ---------------------- MODELOS ----------------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Course(db.Model):  # NUEVO
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(200))

class Enrollment(db.Model):  # NUEVO
    id = db.Column(db.Integer, primary_key=True)
    student_name = db.Column(db.String(100), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    course = db.relationship("Course")

class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_name = db.Column(db.String(100), nullable=False)
    course = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    career = db.Column(db.String(50), nullable=False)
    grade = db.Column(db.String(10), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

careers = [
    "Ingeniería de Sistemas","Medicina","Derecho","Arquitectura","Psicología",
    "Economía","Administración","Enfermería","Comunicación","Biología"
]

# ---------------------- LOGIN ----------------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------------- RUTAS ----------------------
@app.route('/')
def index():
    return redirect(url_for('login'))

# ---------- REGISTER ----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if User.query.filter_by(username=username).first():
            flash("El usuario ya existe", "error")
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)
        user = User(username=username, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        flash("Usuario registrado correctamente", "success")
        return redirect(url_for('login'))
    return render_template('register.html')

# ---------- LOGIN ----------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username')).first()

        if not user or not check_password_hash(user.password, request.form.get('password')):
            flash("Credenciales incorrectas", "error")
            return redirect(url_for('login'))

        login_user(user)
        return redirect(url_for('dashboard'))
    return render_template('login.html')

# ---------- LOGOUT ----------
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ---------- DASHBOARD PRINCIPAL ----------
@app.route('/dashboard')
@login_required
def dashboard():
    total_courses = Course.query.count()
    total_enrollments = Enrollment.query.count()
    total_notes = Note.query.count()

    return render_template(
        "dashboard.html",
        total_courses=total_courses,
        total_enrollments=total_enrollments,
        total_notes=total_notes
    )

# ============================================================
#               GESTIÓN DE CURSOS (NUEVO)
# ============================================================

@app.route('/courses')
@login_required
def courses():
    all_courses = Course.query.all()
    return render_template("courses.html", courses=all_courses)

@app.route('/add_course', methods=['GET', 'POST'])
@login_required
def add_course():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')

        course = Course(name=name, description=description)
        db.session.add(course)
        db.session.commit()

        flash("Curso agregado", "success")
        return redirect(url_for('courses'))
    return render_template("add_course.html")

@app.route('/edit_course/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_course(id):
    course = Course.query.get_or_404(id)

    if request.method == 'POST':
        course.name = request.form.get('name')
        course.description = request.form.get('description')
        db.session.commit()
        flash("Curso actualizado", "success")
        return redirect(url_for('courses'))

    return render_template("edit_course.html", course=course)

@app.route('/delete_course/<int:id>')
@login_required
def delete_course(id):
    course = Course.query.get_or_404(id)
    db.session.delete(course)
    db.session.commit()
    flash("Curso eliminado", "success")
    return redirect(url_for('courses'))

# ============================================================
#               INSCRIPCIONES (NUEVO)
# ============================================================

@app.route('/enrollments')
@login_required
def enrollments():
    list_enrollments = Enrollment.query.all()
    courses = Course.query.all()
    return render_template("enrollments.html", enrollments=list_enrollments, courses=courses)

@app.route('/add_enrollment', methods=['POST'])
@login_required
def add_enrollment():
    student = request.form.get('student_name')
    course_id = request.form.get('course_id')

    enrollment = Enrollment(student_name=student, course_id=course_id)
    db.session.add(enrollment)
    db.session.commit()
    flash("Estudiante inscrito correctamente", "success")
    return redirect(url_for('enrollments'))

# ============================================================
#         PUBLICACIÓN GENERAL DE NOTAS (NUEVO)
# ============================================================

@app.route('/public_notes')
def public_notes():
    notes = Note.query.all()
    return render_template("public_notes.html", notes=notes)

# ============================================================
#              REGISTRO DE NOTAS (YA EXISTENTE)
# ============================================================

@app.route('/notes')
@login_required
def notes():
    notes = Note.query.filter_by(user_id=current_user.id).all()
    return render_template("notes.html", notes=notes)

@app.route('/add_note', methods=['GET', 'POST'])
@login_required
def add_note():
    if request.method == 'POST':
        note = Note(
            student_name=request.form.get('student_name'),
            course=request.form.get('course'),
            subject=request.form.get('subject'),
            career=request.form.get('career'),
            grade=request.form.get('grade'),
            user_id=current_user.id
        )
        db.session.add(note)
        db.session.commit()
        flash("Nota agregada", "success")
        return redirect(url_for('notes'))

    return render_template('add_note.html', careers=careers)

# ---------------------- INICIO ----------------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
