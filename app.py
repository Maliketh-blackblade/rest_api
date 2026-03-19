from datetime import timedelta
from flask import Flask, request, jsonify, render_template
from flask_cors import *
import mysql.connector
from mysql.connector import Error, IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity

app = Flask(__name__)
app.config['JWT_SECRET_KEY'] = 'your_jwt_secret_key'  # Ändra detta till din hemliga nyckel
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(minutes=1)  # Token utgår efter 1 timme (3600 sekunder)
jwt = JWTManager(app)

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',  # Ändra detta till ditt MySQL-användarnamn
    'password': '',  # Ändra detta till ditt MySQL-lösenord
    'database': 'helloworld'  
}

@app.route('/protected', methods=['GET'])
@jwt_required()
def protected():
    current_user = get_jwt_identity()
    return jsonify({'Logged in as': current_user}), 200

def get_db_connection():
    """Skapa och returnera en databasanslutning"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"Fel vid anslutning till MySQL: {e}")
        return None

def is_valid_user_data(data):
    # Ensure all required user fields are present before hashing/storing
    return data and 'username' in data and 'password' in data and 'name' in data and 'email' in data

@app.route('/', methods=['GET'])
def index():
    return '''<h1> Dokumentation för API:et </h1>
    <ul>
        <li> GET /users - Hämtar alla användare </li><br>
        <li> GET /protected - Hämtar skyddad information (behöver JWT-token) </li><br>
        <li> GET /users/user_id - Hämtar en användare baserat på ID </li><br>
        <li> POST /users - Skapar en ny användare (behöver JWT-token) </li><br>
        <li> PUT /users/:user_id - Uppdaterar en användare baserat på ID (behöver JWT-token) </li><br>
        <li> GET /me - Hämtar information om den inloggade användaren (behöver JWT-token) </li><br>
        <li> POST /login - Loggar in en användare och returnerar en JWT-token </li><br>
    </ul>''' 

@app.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user_sql(user_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        if not connection:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = connection.cursor(dictionary=True)
        sql = "SELECT * FROM list_of_users WHERE id = %s"
        cursor.execute(sql, (user_id,))
        user = cursor.fetchone()
        if not user:
            return jsonify({'error': 'User Not Found'}), 404
        return jsonify(user)
    except Error:
        return jsonify({"error": "Something went wrong"}), 500
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route('/users', methods=['GET'])
@jwt_required()
def get_users_sql():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        if not connection:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = connection.cursor(dictionary=True)
        sql = "SELECT * FROM list_of_users"
        cursor.execute(sql)
        users = cursor.fetchall()
        if not users:
            return jsonify({'error': 'No Users Found'}), 404
        return jsonify(users)
    except Error:
        return jsonify({"error": "Something went wrong"}), 500
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

@app.route('/users', methods=['POST'])
@jwt_required()
def add_user():
    data = request.get_json(silent=True)

    connection = None
    cursor = None
    try:
        if not is_valid_user_data(data):
            return jsonify({"Error": "Missing a field"}), 422

        username = data.get('username')
        password = data.get('password')
        name = data.get('name')
        email = data.get('email')

        connection = get_db_connection()
        if not connection:
            return jsonify({"Error": "Database connection failed"}), 500

        cursor = connection.cursor()
        hashed_password = generate_password_hash(password)
        sql = "INSERT INTO list_of_users (username, password, name, email) VALUES (%s, %s, %s, %s)"
        cursor.execute(sql, (username, hashed_password, name, email))

        connection.commit()
        user_id = cursor.lastrowid

        user = {
            "id": user_id,
            "username": username,
            "name": name,
            "email": email
        }
        return jsonify(user), 201
    except IntegrityError:
        return jsonify({'error': 'Username already exists'}), 400
    except Error as e:
        print(f"Error: {e}")
        return jsonify({"Error": "An error occurred while adding the user"}), 500
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

# @app.route('/users/<int:user_id>', methods=['GET'])
# @jwt_required()
# def get_user(user_id):
#     for user in users:
#         if user["id"] == user_id: 
#             return jsonify(user)
#     return jsonify({'error': 'User Not Found'}), 404

# @app.route('/users_name', methods=['GET'])
# def get_user_by_name():
#     name = []
#     for user in users: 
#         name.append(user["name"])  
#     return jsonify(name)

# @app.route('/users', methods=['GET'])
# def get_users(): 
#     return jsonify(users)

@app.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):

    cursor = None
    connection = None
    data = request.get_json(silent=True)

    # Validate required fields before accessing them
    if not is_valid_user_data(data):
        return jsonify({"Error": "Missing a field"}), 422

    username = data.get('username')
    password = data.get('password')
    name = data.get('name')
    email = data.get('email')

    try:
        connection = get_db_connection()
        if not connection:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = connection.cursor(dictionary=True)
        hashed_password = generate_password_hash(password)
        # skapa databaskoppling (kod bortklippt) och använd UPDATE för att uppdatera databasen
        sql = """UPDATE list_of_users SET username = %s, password = %s, name = %s, email = %s WHERE id = %s"""
        cursor.execute(sql, (username, hashed_password, name, email, user_id))
        connection.commit()
        return jsonify({'message': 'user updated'}), 200
    except Error as e: 
        print(f"Error parsing JSON: {e}")
        return jsonify({"error": "Invalid JSON format"}), 400
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

@app.route('/me', methods=['GET'])
@jwt_required()
def me():

    cursor = None
    connection = None

    current_user = get_jwt_identity()
    try:
        connection = get_db_connection()
        if not connection:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = connection.cursor(dictionary=True)
        sql = "SELECT id, username, name, email FROM list_of_users WHERE username = %s"
        cursor.execute(sql, (current_user,))
        user = cursor.fetchone()
        if not user:
            return jsonify({'error': 'User Not Found'}), 404
        if 'password' in user:
            del user['password']
        return jsonify(user), 200
    except Error as e:
        print(f"Error: {e}")
        return jsonify({"error": "An error occurred while fetching user data"}), 500
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

@app.route('/login', methods=['POST'])
def login():
    """User login"""
    cursor = None
    connection = None
    data = request.get_json(silent=True)

    # Validate expected login fields (username + password)
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({"error": "Missing username or password"}), 422

    username = data.get('username')
    password = data.get('password')

    try:
        connection = get_db_connection()
        if not connection:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = connection.cursor(dictionary=True)
        sql = "SELECT * FROM list_of_users WHERE username = %s"
        cursor.execute(sql, (username, ))
        user = cursor.fetchone()

        if not user or not check_password_hash(user['password'], password):
            return jsonify({'error': 'Invalid username or password'}), 401

        access_token = create_access_token(identity=username)

        if 'password' in user:
            del user['password']
        return jsonify({"access_token": access_token}), 200
    except Error as e:
        print(f"Error: {e}")
        return jsonify({'error': 'database error'}), 500
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

if __name__ == "__main__":
    app.run(debug=True, port=5500)