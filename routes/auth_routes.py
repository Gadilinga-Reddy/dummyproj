from flask import Blueprint, request, jsonify
from auth import login_user, create_user_access_token
from models import User, mysql

auth_bp = Blueprint('auth', __name__)

# -------------------- LOGIN --------------------
@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Login route
    Expects JSON: { "email": "user@example.com", "password": "password123" }
    Returns: access_token, user info
    """
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400
    
    email = data['email']
    password = data['password']
    
    token, error = login_user(email, password)
    if error:
        return jsonify({'error': error}), 401
    
    user = User.get_user_by_email(email)
    
    return jsonify({
        'access_token': token,
        'message': 'Login successful',
        'user': {
            'id': user['id'],
            'name': user['name'],
            'email': user['email'],
            'phone': user['phone'],
            'status': user['status'],
            'user_type': user['user_type']
        }
    }), 200

# -------------------- REGISTER --------------------
@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Register route
    Expects JSON: { "name": "", "email": "", "password": "", "user_type": "parent" }
    """
    data = request.get_json()
    required_fields = ['name', 'email', 'password', 'user_type']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    if User.get_user_by_email(data['email']):
        return jsonify({'error': 'User with this email already exists'}), 400

    user_id = User.create_user(
        name=data['name'],
        email=data['email'],
        password=data['password'],
        user_type=data['user_type'],
        phone=data.get('phone')
    )

    user = User.get_user_by_id(user_id)
    token = create_user_access_token(user)

    return jsonify({
        'access_token': token,
        'message': 'Registration successful',
        'user': {
            'id': user['id'],
            'name': user['name'],
            'email': user['email'],
            'phone': user['phone'],
            'status': user['status'],
            'user_type': user['user_type']
        }
    }), 201

# -------------------- TEST ENDPOINT --------------------
@auth_bp.route('/ping', methods=['GET'])
def ping():
    return jsonify({'message': 'Auth service is running!'}), 200
