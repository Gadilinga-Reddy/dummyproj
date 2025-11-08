from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from models import User

jwt = JWTManager()

def init_auth(app):
    jwt.init_app(app)

# This tells JWT what the identity object is when creating a token
@jwt.user_identity_loader
def user_identity_lookup(user):
    # user is the dictionary returned by your User.get_user_by_email or get_user_by_id
    return str(user['id'])  # must be string to avoid "Subject must be a string" error

# This tells JWT how to load a user from a token
@jwt.user_lookup_loader
def user_lookup_callback(_jwt_header, jwt_data):
    identity = jwt_data["sub"]
    # Convert identity back to integer for DB lookup
    return User.get_user_by_id(int(identity))

# Utility to create access token
def create_user_access_token(user):
    """
    user: dict returned from User.get_user_by_email or get_user_by_id
    """
    access_token = create_access_token(identity=user)
    return access_token

# Example login function you can call in your login route
def login_user(email, password):
    user = User.get_user_by_email(email)
    if not user:
        return None, "Invalid email or password"
    
    if not User.verify_password(user['password'], password):
        return None, "Invalid email or password"
    
    token = create_user_access_token(user)
    return token, None
