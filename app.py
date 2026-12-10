"""Recipe Box API — BE104 course skeleton.

A working Flask + SQLite CRUD API for recipes. It stores data perfectly —
and it trusts everyone. There is no authentication and no authorization yet.
That is the point: you will add both, lesson by lesson, in Units 2 and 3.
"""

import sqlite3

import os

from dotenv import load_dotenv
load_dotenv()

JWT_SECRET = os.environ["JWT_SECRET"]

import jwt
from jwt import ExpiredSignatureError
from datetime import datetime, timedelta

from flask import Flask, g, jsonify, request

from werkzeug.security import generate_password_hash, check_password_hash

def hash_password(plain_password: str) -> str:
    return generate_password_hash(plain_password)

def verify_password(stored_hash: str, candidate_password: str) -> bool:
    return check_password_hash(stored_hash, candidate_password)

DATABASE = "recipes.db"

app = Flask(__name__)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
    }


@app.get("/")
def hello():
    return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})

@app.post("/register")
def register():
    data = request.get_json(silent=True) or {}

    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    # basic validation: all three must be present and non-empty
    if not username or not email or not password:
        return jsonify({"error": "Invalid registration data"}), 400

    db = get_db()
    password_hash = hash_password(password)

    try:
        db.execute(
            """
            INSERT INTO users (username, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (username, email, password_hash),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "Username or email already taken"}), 409
    
    return jsonify({"status": "ok"}), 201

@app.post("/login")
def login():
    data = request.get_json(silent=True) or {}

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "Invalid login data"}), 400

    db = get_db()
    user = db.execute(
        """
        SELECT id, username, password_hash, role
        FROM users
        WHERE username = ?
        """,
        (username,),
    ).fetchone()

    auth_error = jsonify({"error": "Invalid username or password"}), 401

    if user is None:
        return auth_error

    stored_hash = user["password_hash"]

    if not check_password_hash(stored_hash, password):
        return auth_error

    payload = {
        "sub": str(user["id"]),
        "username": user["username"],
        "role": user["role"],
        "exp": datetime.utcnow() + timedelta(minutes=30),
    }

    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")

    return jsonify({
        "status": "ok",
        "user": {
            "id": user["id"],
            "username": user["username"],
        },
        "token": token,
    }), 200


@app.get("/recipes")
def list_recipes():
    rows = get_db().execute("SELECT * FROM recipes ORDER BY id").fetchall()
    return jsonify([recipe_to_dict(r) for r in rows])


@app.get("/recipes/<int:recipe_id>")
def get_recipe(recipe_id):
    row = get_db().execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    if row is None:
        return jsonify({"error": "recipe not found"}), 404
    return jsonify(recipe_to_dict(row))


@app.post("/recipes")
def create_recipe():
    auth_header = request.headers.get("Authorization")
    if auth_header is None:
        return jsonify({"error": "Missing Authorization header"}), 401

    parts = auth_header.split()

    if len(parts) != 2 or parts[0].lower() != "bearer":
        return jsonify({"error": "Invalid Authorization header format"}), 401

    token = parts[1]

    try:
        claims = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"]
        )
    except ExpiredSignatureError:
        return jsonify({"error": "Token has expired, please log in again"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"error": "Invalid token"}), 401

    identity = claims.get("sub")
    print(identity)
    
    data = request.get_json(silent=True)
    if not data or not data.get("title") or not data.get("ingredients"):
        return jsonify({"error": "title and ingredients are required"}), 400
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO recipes (title, ingredients, instructions, is_public, owner_id)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                data["title"],
                data["ingredients"],
                data.get("instructions", ""),
                1 if data.get("is_public", True) else 0,
                identity,
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409
    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    return jsonify(recipe_to_dict(row)), 201


@app.patch("/recipes/<int:recipe_id>")
def update_recipe(recipe_id):
    auth_header = request.headers.get("Authorization")
    if auth_header is None:
            return jsonify({"error": "Missing Authorization header"}), 401
    
    parts = auth_header.split()
    
    if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({"error": "Invalid Authorization header format"}), 401
    
    token = parts[1]
    
    try:
            claims = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=["HS256"]
            )
    except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401
    
    identity = claims.get("sub")
    role = claims.get("role")
    print(identity)
        
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "a JSON body is required"}), 400
    fields, values = [], []
    for column in ("title", "ingredients", "instructions"):
        if column in data:
            fields.append(f"{column} = ?")
            values.append(data[column])
    if "is_public" in data:
        fields.append("is_public = ?")
        values.append(1 if data["is_public"] else 0)
    if not fields:
        return jsonify({"error": "nothing to update"}), 400
    
    db = get_db()

    row = db.execute(
         "SELECT * FROM recipes WHERE id = ?",
         (recipe_id,)
    ).fetchone()

    if row is None:
         return jsonify({"error": "recipe not found"}), 404

    if str(row["owner_id"]) != str(identity) and role != "admin":
         return jsonify({"error": "forbidden: you do not own this recipe"}), 403

    values.append(recipe_id)
    try:
        cur = db.execute(
            f"UPDATE recipes SET {', '.join(fields)} WHERE id = ?", values
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409
    
    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    return jsonify(recipe_to_dict(row))


@app.delete("/recipes/<int:recipe_id>")
def delete_recipe(recipe_id):
    auth_header = request.headers.get("Authorization")
    if auth_header is None:
            return jsonify({"error": "Missing Authorization header"}), 401
    
    parts = auth_header.split()
    
    if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({"error": "Invalid Authorization header format"}), 401
    
    token = parts[1]
    
    try:
            claims = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=["HS256"]
            )
    except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401
    
    identity = claims.get("sub")
    role = claims.get("role")
    print(identity)
        
    db = get_db()

    row = db.execute(
         "SELECT * FROM recipes WHERE id = ?",
         (recipe_id,)
    ).fetchone()

    if row is None:
         return jsonify({"error": "recipe not found"}), 404

    if str(row["owner_id"]) != str(identity) and role != "admin":
         return jsonify({"error": "forbidden: you do not own this recipe"}), 403
    
    cur = db.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "recipe not found"}), 404
    return "", 204

if __name__ == "__main__":
    test_hash = hash_password("secret123")
    print("HASH:", test_hash)
    print("OK:", verify_password(test_hash, "secret123"))
    print("BAD:", verify_password(test_hash, "wrongpass"))

if __name__ == "__main__":
    app.run(port=5001, debug=True)
