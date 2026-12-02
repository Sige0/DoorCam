import logging
import os
import threading
import time

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import LoginManager, UserMixin, login_required, login_user, logout_user
from werkzeug.security import check_password_hash

MAX_FAILS = 5
LOCK_SECONDS = 300

log = logging.getLogger(__name__)

bp = Blueprint("auth", __name__)

# failed logins per IP: (count, locked until)
failed_logins = {}
failed_lock = threading.Lock()

login_manager = LoginManager()
login_manager.login_view = "auth.login"


class User(UserMixin):
    def __init__(self, username):
        self.id = username


@login_manager.user_loader
def load_user(user_id):
    if user_id == os.getenv("LOGIN_USER"):
        return User(user_id)
    return None


def _is_locked(ip):
    with failed_lock:
        locked_until = failed_logins.get(ip, (0, 0))[1]
    return time.time() < locked_until


def _add_fail(ip):
    with failed_lock:
        count = failed_logins.get(ip, (0, 0))[0] + 1
        if count >= MAX_FAILS:
            failed_logins[ip] = (0, time.time() + LOCK_SECONDS)
            log.warning("Login locked for %s after %d failed attempts", ip, MAX_FAILS)
        else:
            failed_logins[ip] = (count, 0)
            log.info("Failed login from %s", ip)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ip = request.remote_addr
        if _is_locked(ip):
            flash("Zu viele Fehlversuche. Bitte in 5 Minuten nochmals versuchen.")
            return render_template("login.html")

        username = request.form.get("username", "")
        password = request.form.get("password", "")
        pw_hash = os.getenv("LOGIN_PASSWORD_HASH", "")

        if username == os.getenv("LOGIN_USER") and pw_hash and check_password_hash(pw_hash, password):
            with failed_lock:
                failed_logins.pop(ip, None)
            remember = request.form.get("remember") == "on"
            login_user(User(username), remember=remember)
            return redirect(url_for("index"))

        _add_fail(ip)
        time.sleep(1)  # slow down password guessing
        flash("Benutzername oder Passwort falsch")

    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
