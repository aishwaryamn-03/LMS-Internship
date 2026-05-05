from functools import wraps
from flask import Flask, render_template, request, url_for, flash, redirect, session
from models import User, Course
from config import Config
from extensions import db

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

with app.app_context():
    db.create_all()

@app.route("/home")
def home():
    return render_template("home.html")


# ✅ REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username").strip()
        password = request.form.get("password").strip()
        email = request.form.get("email").strip()
        role = request.form.get("role")

        if not username:
            flash("Username is required", "error")
            return render_template("register.html")

        if len(password) < 4:
            flash("Password must be at least 4 characters", "error")
            return render_template("register.html")

        if not email or "@" not in email:
            flash("Enter a valid email", "error")
            return render_template("register.html")

        if role not in ["student", "teacher"]:
            flash("Invalid role", "error")
            return render_template("register.html")

        if User.query.filter_by(username=username).first():
            flash("Username already exists", "error")
            return render_template("register.html")

        if User.query.filter_by(email=email).first():
            flash("Email already exists", "error")
            return render_template("register.html")

        try:
            user = User(
                username=username,
                password=password,
                email=email,
                role=role
            )
            db.session.add(user)
            db.session.commit()

            # ✅ Auto login after registration
            session["user_id"] = user.id
            session["role"] = user.role
            session["username"] = user.username
            session.permanent = True

            flash("Registration successful!", "success")
            return redirect(url_for("home"))

        except Exception as e:
            db.session.rollback()
            print(e)  # helpful for debugging
            flash("Something went wrong, try again.", "error")
            return render_template("register.html")

    return render_template("register.html")


# ✅ LOGIN
@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username").strip()
        password = request.form.get("password").strip()

        if not username or not password:
            flash("Username and password required", "error")
            return render_template("login.html")

        user = User.query.filter_by(username=username).first()

        # ✅ FIXED PASSWORD CHECK
        if not user or user.password != password:
            flash("Invalid username or password", "error")
            return render_template("login.html")

        session["user_id"] = user.id
        session["role"] = user.role
        session["username"] = user.username
        session.permanent = True

        flash("Logged in successfully", "success")
        return redirect(url_for("home"))

    return render_template("login.html")


# ✅ LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out", "success")
    return redirect(url_for("home"))


# ✅ LOGIN REQUIRED DECORATOR
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in first", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/account")
@login_required
def account():
    return render_template("account.html")


@app.route("/teacher")
@login_required
def teacher():
    return render_template("teacher.html")


@app.route("/courses")
@login_required
def courses():
    all_courses = Course.query.all()
    return render_template("courses.html", courses=all_courses)


@app.route("/course/<int:course_id>")
@login_required
def course_details(course_id):
    course = Course.query.get_or_404(course_id)
    return render_template("course_details.html", course=course)


@app.route("/course/delete/<int:course_id>", methods=["POST"])
@login_required
def delete_course(course_id):
    if session.get("role") != "teacher":
        flash("Only teachers can delete courses", "error")
        return redirect(url_for("courses"))

    course = Course.query.get_or_404(course_id)
    db.session.delete(course)
    db.session.commit()
    flash("Course deleted successfully", "success")
    return redirect(url_for("courses"))


@app.route("/course/add", methods=["GET", "POST"])
@login_required
def add_course():
    if session.get("role") != "teacher":
        flash("Only teachers can add courses", "error")
        return redirect(url_for("courses"))

    if request.method == "POST":
        title = request.form.get("title")
        description = request.form.get("description")
        instructor = session.get("username")

        if not title or not description:
            flash("All fields are required", "error")
            return render_template("add_course.html")

        new_course = Course(
            title=title,
            description=description,
            instructor=instructor
        )

        db.session.add(new_course)
        db.session.commit()

        flash("Course added successfully", "success")
        return redirect(url_for("courses"))

    return render_template("add_course.html")


if __name__ == "__main__":
    app.run(debug=True)