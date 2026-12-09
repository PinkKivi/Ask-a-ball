import random

from flask import render_template, request, redirect, url_for, flash
from flask_login import (
    login_user, logout_user, login_required, current_user
)

from config import app, db
from models import User, Question

ANSWERS = [
    "✅️ Да",
    "✅️ Большая вероятность этого",
    "✅️ Так точно",
    "🟦 Может быть",
    "🟦 Возможно",
    "🟦 Ожидай",
    "🟦 50/50",
    "🟥 Нет",
    "🟥 Не надейся",
    "🟥 Такого не будет",
    "🟨 Спросите позже",
    "🟨 Шар не может сейчас ответить",
    "🟨 Измените свой запрос",
]


# ---------- Главная: вопрос-ответ ----------

@app.route("/", methods=["GET", "POST"])
def index():
    answer = None
    error = None
    question = ""

    if request.method == "POST":
        if not current_user.is_authenticated:
            return redirect(url_for("login"))

        question = (request.form.get("question") or "").strip()

        if not question:
            error = "Пожалуйста, введите вопрос"
        elif len(question) > 200:
            error = "Слишком длинный вопрос"
        else:
            answer = random.choice(ANSWERS)
            db.session.add(Question(
                text=question,
                answer=answer,
                user_id=current_user.id,
            ))
            db.session.commit()

    return render_template(
        "index.html",
        answer=answer,
        error=error,
        question=question,
    )


# ---------- Регистрация ----------

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    error = None
    username = ""

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        password2 = request.form.get("password2") or ""

        if not username:
            error = "Введите имя пользователя"
        elif len(username) < 3 or len(username) > 32:
            error = "Имя пользователя должно быть от 3 до 32 символов"
        elif not password:
            error = "Введите пароль"
        elif len(password) < 6:
            error = "Пароль должен быть не короче 6 символов"
        elif password != password2:
            error = "Пароли не совпадают"
        elif User.query.filter_by(username=username).first():
            error = "Такое имя уже занято"
        else:
            user = User(username=username)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Регистрация прошла успешно")
            return redirect(url_for("index"))

    return render_template("register.html", error=error, username=username)


# ---------- Вход ----------

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    error = None
    username = ""

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        user = User.query.filter_by(username=username).first()

        if not user or not user.check_password(password):
            error = "Неверное имя пользователя или пароль"
        else:
            login_user(user)
            return redirect(url_for("index"))

    return render_template("login.html", error=error, username=username)


# ---------- Выход ----------

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Вы вышли из аккаунта")
    return redirect(url_for("index"))


# ---------- История ----------

@app.route("/history")
@login_required
def history():
    questions = (
        Question.query
        .filter_by(user_id=current_user.id)
        .order_by(Question.created_at.desc())
        .all()
    )
    return render_template("history.html", questions=questions)


@app.route("/history/<int:qid>/delete", methods=["POST"])
@login_required
def delete_question(qid: int):
    q = db.session.get(Question, qid)
    if q is None or q.user_id != current_user.id:
        flash("Запрос не найден")
        return redirect(url_for("history"))

    db.session.delete(q)
    db.session.commit()
    flash("Запрос удалён")
    return redirect(url_for("history"))


@app.route("/history/clear", methods=["POST"])
@login_required
def clear_history():
    Question.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    flash("История очищена")
    return redirect(url_for("history"))