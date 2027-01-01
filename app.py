import os
import secrets
from flask import Flask, render_template, request, redirect, session, flash, abort
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
cloud = bool(os.getenv("CLOUD") or os.getenv("RENDER"))
url = os.getenv("DATABASE_URL", "sqlite:///cloudoptima.db")
if cloud and (not url.startswith("postgresql://") or not os.getenv("SECRET_KEY")):
    raise RuntimeError("Configure DATABASE_URL (Neon PostgreSQL) and SECRET_KEY")
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
    SESSION_COOKIE_SECURE=cloud, SESSION_COOKIE_SAMESITE="Lax",
    SQLALCHEMY_DATABASE_URI=url.replace("postgresql://", "postgresql+psycopg://", 1),
    SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
    MAX_CONTENT_LENGTH=16384
)
db = SQLAlchemy(app)
from simulator import compare, FIELDS, DEFAULT, GOALS
import io, csv
from flask import Response
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), unique=True, nullable=False)
    password_hash = db.Column(db.Text, nullable=False)

class Experiment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.ForeignKey("student.id"), nullable=False, index=True)
    settings = db.Column(db.JSON, nullable=False)
    goal = db.Column(db.String(10), nullable=False)

with app.app_context():
    db.create_all()

@app.before_request
def protect():
    if request.method == "POST" and (not session.get("token") or
            session["token"] != request.form.get("token")):
        abort(400)
    session.setdefault("token", secrets.token_hex(24))

@app.after_request
def private(response):
    response.headers["Cache-Control"] = "no-store"
    return response

@app.post("/account/<action>")
def account(action):
    if action == "logout":
        session.clear()
        return redirect("/")
    email = request.form["email"].strip().lower()
    password = request.form["password"]
    if not 8 <= len(password) <= 128 or "@" not in email or len(email)>254:
        flash("Enter a valid email and a password of 8–128 characters.")
        return redirect("/")
    if action == "register":
        db.session.add(Student(email=email, password_hash=generate_password_hash(password)))
        try:
            db.session.commit()
            flash("Account created. Sign in to open your lab book.")
        except IntegrityError:
            db.session.rollback()
            flash("Email already registered. Sign in instead.")
    elif action == "login":
        student = Student.query.filter_by(email=email).first()
        if student and check_password_hash(student.password_hash, password):
            session.clear()
            session["uid"] = student.id
        else:
            flash("Incorrect email or password.")
    else:
        abort(404)
    return redirect("/")

def owned(number):
    if not session.get('uid'):
        abort(403)
    return Experiment.query.filter_by(student_id=session['uid'], id=number).first_or_404()

@app.get('/')
def home():
    student = db.session.get(Student, session['uid']) if session.get('uid') else None
    if not student:
        return render_template('index.html', register='register' in request.args)
    history = Experiment.query.filter_by(student_id=student.id).order_by(Experiment.id.desc()).limit(20).all()
    run = owned(request.args.get('run', type=int)) if 'run' in request.args else None
    params = run.settings if run else DEFAULT
    goal = run.goal if run else 'cost'
    rows = compare(params)
    best = min(r[goal] for r in rows)
    return render_template('index.html', student=student, fields=FIELDS, params=params,
        history=history, run=run, rows=rows, goals=GOALS, goal=goal, best=best,
        winners=[r['name'] for r in rows if r[goal]==best],
        peak=max(r['time'] for r in rows), high=max(r[goal] for r in rows))

@app.post('/run')
def run():
    if not session.get('uid'):
        abort(403)
    p = {k:request.form.get(k, type=int) for k in FIELDS}
    goal = request.form.get('goal')
    if goal not in GOALS:
        abort(400)
    try:
        compare(p)
    except ValueError as e:
        flash(str(e))
        return redirect('/')
    item = Experiment(student_id=session['uid'], settings=p, goal=goal)
    db.session.add(item)
    db.session.commit()
    return redirect('/?run='+str(item.id))

@app.post('/delete/<int:number>')
def delete(number):
    db.session.delete(owned(number))
    db.session.commit()
    return redirect('/')

@app.get('/csv/<int:number>')
def download(number):
    item = owned(number)
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(['Goal', *FIELDS])
    w.writerow([item.goal]+[item.settings[k] for k in FIELDS])
    w.writerow(['Policy','Hosts','Finish_min','INR','kWh','CPU_percent'])
    rows = compare(item.settings)
    for r in rows:
        w.writerow([r[k] for k in ('name','active','time','cost','energy','util')])
    w.writerow(['Policy','VM','DC','Host','Start_min','Duration_min','End_min'])
    for r in rows:
        w.writerows([[r['name']]+line for line in r['trace']])
    return Response(f.getvalue(), mimetype='text/csv', headers={
        'Content-Disposition':f'attachment; filename=CloudOptima-{number}.csv'})

if __name__ == '__main__':
    app.run(port=5000)
