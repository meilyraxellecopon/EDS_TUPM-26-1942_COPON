"""Flask entry point: routes and authentication only. Analysis lives in analysis/."""
import json

from flask import (Flask, abort, flash, redirect, render_template, send_from_directory,
                   url_for)
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash

import config
from analysis import PipelineError, load_cached_results, run_pipeline
from forms import ActionForm, LoginForm, RegisterForm
from models import User, db

app = Flask(__name__, instance_relative_config=True)
app.config.update(
    SECRET_KEY=config.SECRET_KEY,
    SQLALCHEMY_DATABASE_URI=config.DATABASE_URI,
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
if config.SECRET_KEY_IS_TEMPORARY:
    print("WARNING: SECRET_KEY not set; using a temporary key (sessions reset on restart). "
          "See README.md.")

config.INSTANCE_DIR.mkdir(exist_ok=True)
print("DEBUG: app folder      :", config.BASE_DIR)
print("DEBUG: templates folder:", app.template_folder, "->", (config.BASE_DIR / "templates").is_dir())
print("DEBUG: style.css found :", (config.BASE_DIR / "static" / "css" / "style.css").exists())
print("DEBUG: database file   :", config.INSTANCE_DIR / "app.db")
db.init_app(app)
CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please sign in to open the research dashboard."

with app.app_context():
    db.create_all()  # creates an empty account database if none exists


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


@app.context_processor
def inject_globals():
    css = config.BASE_DIR / "static" / "css" / "style.css"
    return {"cfg": config, "action_form": ActionForm(),
            "asset_v": int(css.stat().st_mtime) if css.exists() else 0}


# ---------------------------------------------------------------- public pages
@app.route("/")
def home():
    return render_template("home.html", results=load_cached_results())


@app.route("/methodology")
def methodology():
    return render_template("methodology.html", results=load_cached_results())


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        try:
            db.session.add(User(email=email, password=generate_password_hash(form.password.data)))
            db.session.commit()
        except Exception:  # e.g. race condition on the unique email
            db.session.rollback()
            flash("Registration failed. That email may already be registered.", "error")
            return render_template("register.html", form=form)
        flash("Registration successful! You can now sign in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Signed in successfully.", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("login.html", form=form)


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()  # session ends BEFORE the confirmation page is shown
    return redirect(url_for("signed_out"))


@app.route("/signed-out")
def signed_out():
    return render_template("signed_out.html")


# ------------------------------------------------------------ protected pages
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", results=load_cached_results())


@app.route("/data")
@login_required
def data_view():
    results, preview = load_cached_results(), None
    if results and config.CLEAN_CSV.is_file():
        import pandas as pd
        cols = ["date", "T2M", "RH2M", "WS2M", "ALLSKY_SFC_SW_DWN", "VPD", "ET0", "group"]
        preview = pd.read_csv(config.CLEAN_CSV, usecols=cols).head(25).round(3).to_dict("records")
    return render_template("data.html", results=results, preview=preview, cols=[
        "date", "T2M", "RH2M", "WS2M", "ALLSKY_SFC_SW_DWN", "VPD", "ET0", "group"])


@app.route("/run-analysis", methods=["POST"])
@login_required
def run_analysis():
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    try:
        res = run_pipeline()
        flash(f"Analysis complete: {res['meta']['n_rows']} days analysed in "
              f"{res['timing']['total_s']} s.", "success")
    except PipelineError as exc:
        flash(f"Analysis could not run: {exc}", "error")
    except Exception as exc:  # unexpected: readable message, details to console
        app.logger.exception("Pipeline failure")
        flash(f"Unexpected error while running the analysis ({type(exc).__name__}). "
              "See the server console for details.", "error")
    return redirect(url_for("dashboard"))


def _serve(folder, filename):
    if not folder.is_dir():
        abort(404)
    return send_from_directory(folder, filename)


@app.route("/outputs/static/<path:filename>")
@login_required
def output_graph(filename):
    return _serve(config.OUT_STATIC, filename)


@app.route("/outputs/animations/<path:filename>")
@login_required
def output_animation(filename):
    return _serve(config.OUT_ANIM, filename)


@app.route("/outputs/tables/<path:filename>")
@login_required
def output_table(filename):
    return _serve(config.OUT_TABLES, filename)


@app.route("/outputs/cleaned-data.csv")
@login_required
def output_cleaned():
    if not config.CLEAN_CSV.is_file():
        abort(404)
    return send_from_directory(config.CLEAN_CSV.parent, config.CLEAN_CSV.name)


# ---------------------------------------------------------------- error pages
@app.errorhandler(CSRFError)
def csrf_error(e):
    flash("Your form expired or was invalid. Please try again.", "error")
    return redirect(url_for("login"))


@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, message="That page does not exist."), 404


@app.errorhandler(400)
def bad_request(e):
    return render_template("error.html", code=400, message="The request could not be processed."), 400


@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500, message="Something went wrong on our side."), 500


if __name__ == "__main__":
    print("OPEN THIS ADDRESS:  http://127.0.0.1:5055")
    app.run(debug=True, port=5055)
