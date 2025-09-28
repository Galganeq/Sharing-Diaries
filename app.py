import os
from flask import Flask, flash, redirect, render_template, request, session
from flask_session  import Session
from werkzeug.security import check_password_hash, generate_password_hash
import datetime
import sqlite3
from functools import wraps
con =  sqlite3.connect("strona.db", check_same_thread=False)
db= con.cursor()

    
app = Flask(__name__)
app.secret_key = "HelloWorld"

app.config["SESSION_PERMANENT"] = True
app.config["SESSION_TYPE"] = "filesystem"
Session(app)



@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "GET":
        if "user_id" in session:
            return redirect("/home")
        else:
            return render_template("indext.html")
        

@app.route("/password", methods=["GET", "POST"])
def password():
    if request.method == "GET":
        if "user_id" in session:
            return render_template("password.html", ses=True)
        else:
            return redirect("/register")
    else:
        old = request.form.get("Old password")
        new = request.form.get("password")
        con = request.form.get("confirmation")

        if not old:
            return render_template("password.html", error="Provide old password",ses=True)
        if not new:
            return render_template("password.html", error="Provide new password",ses=True)
        if not con:
            return render_template("password.html", error="Confirm new password",ses=True)
        
        if new != con:
            return render_template("password.html", error="Passwords do not match", ses=True)
        

        
        pasw = db.execute("SELECT hash FROM users WHERE id=?", (session["user_id"],)).fetchone()[0] 
        
        if check_password_hash(pasw, old):
            new = generate_password_hash(new)
            db.execute("UPDATE users SET hash=? WHERE id=?", (new, session["user_id"]))
            session.pop("user_id", None)
            return redirect("/login")
        else:
            return render_template("password.html", error= "Provide Correct Old Password",ses=True)
        
     


    
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        if "user_id" in session:
            return redirect("/home")
        return render_template("register.html")
    else:
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")
        if not username or not password or not confirmation:
            return render_template("register.html", error="All fields are required")
        if password != confirmation:
            return render_template("register.html", error="Passwords do not match")
        
        
        exists = (db.execute("SELECT COUNT(*) FROM users WHERE username=?", (username,)))
        bon = (exists.fetchone())
        if bon[0] > 0:
            return render_template("register.html", error="Username already exists")
        

        password = generate_password_hash(password)

        db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", (username, password))
        con.commit()

        

        return redirect("/login")
    
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if "user_id" in session:
            return redirect("/home")
        return render_template("login.html")
    else:
        username = request.form.get("username")
        password = request.form.get("password")
        if not username or not password:
            return render_template("login.html", error="Username and password are required")
        
        user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if user is None or not check_password_hash(user[2], password):
            return render_template("login.html", error="Invalid username or password")
        
        session["user_id"] = user[0]
        return redirect("/home")
    
@app.route("/forum", methods=["GET", "POST"])
def forum():
    
    if request.method == "GET":
        posts = db.execute("SELECT * FROM posts ORDER BY time DESC").fetchall()

        if "user_id" in session:
            ses=True
        else:
            ses=False

        return render_template("forum.html", posts=posts, ses=ses)
    else:
        if not "user_id" in session:
            return redirect("/login")
        title = request.form.get("title")
        content = request.form.get("content")
        if not title or not content:
            if "user_id" in session:
                ses=True
            else:
                ses=False
            
            posts = db.execute("SELECT * FROM posts ORDER BY time DESC").fetchall()
            return render_template("forum.html", posts=posts, error="Title and content are required", ses=ses)
        
        username = db.execute("SELECT username FROM users WHERE id=?", (session["user_id"],)).fetchone()[0]        
        now = datetime.datetime.now()
        formatted_time = now.strftime("%Y-%m-%d %H:%M:%S")
        db.execute("INSERT INTO posts (title,content,username,time,id_user) VALUES (?, ?, ?, ?,?)", (title, content, username, formatted_time, session["user_id"]))
        con.commit()
        return redirect("/forum")
    
@app.route("/post/<int:posts_id>", methods=["GET", "POST"])
def post_detail(posts_id):
    
    if request.method == "GET":
        comments = db.execute("SELECT * FROM comments WHERE post=? ORDER BY time DESC", (posts_id,))
        comments = comments.fetchall()
        posts = db.execute("SELECT * FROM posts WHERE id=?", (posts_id,))
        posts = posts.fetchall()
        if "user_id" in session:
            ses=True
        else:
            ses=False
        return render_template("post.html", posts=posts, comments=comments, ses=ses)
    else:
        if not "user_id" in session:
            return redirect("/login")
        content = request.form.get("comment")
        if not content:
            comments = db.execute("SELECT * FROM comments WHERE post=? ORDER BY time DESC", (posts_id,))
            comments = comments.fetchall()
            posts = db.execute("SELECT * FROM posts WHERE id=?", (posts_id,))
            posts = posts.fetchall()
            error = "Comment must not be empty"
            return render_template("post.html", posts=posts, comments=comments, error=error, ses=True)
        else:
            username = db.execute("SELECT username FROM users WHERE id=?", (session["user_id"],)).fetchone()[0]
            now = datetime.datetime.now()
            formatted_time = now.strftime("%Y-%m-%d %H:%M:%S")
            db.execute("INSERT INTO comments (post,username,time,content) VALUES (?,?,?,?)", (posts_id,username,formatted_time,content))
            con.commit()
            return redirect(f"/post/{posts_id}")


        


@app.route("/home", methods=["GET", "POST"])
def user_home():
    if request.method == "GET":
        if "user_id" not in session:
            return redirect("/login")
        
        ses = True
        username = db.execute("SELECT username FROM users WHERE id=?", (session["user_id"],)).fetchone()[0]
        posts = db.execute("SELECT * FROM posts WHERE id_user=?", (session["user_id"],))
        posts= posts.fetchall()
        return render_template("home.html", user=username, posts=posts, ses=ses)
    else:
        return render_template("home.html")
    

@app.route("/logout")
def logout():
    if "user_id" in session:
        session.pop("user_id", None)
        return redirect("/login")
    else:
        current_url = request.url
        return redirect(f"{current_url}")

    



if __name__=="__main__":
    app.run(debug=True)



