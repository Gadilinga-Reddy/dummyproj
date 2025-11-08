from flask import Flask, jsonify
from flask_cors import CORS
from config import config
from models import init_db, init_tables, mysql
from auth import init_auth
from routes.auth_routes import auth_bp
from routes.admin_routes import admin_bp
from routes.staff_routes import staff_bp
from routes.parent_routes import parent_bp
import os

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    CORS(app)
    init_db(app)
    init_auth(app)
    
    # Create upload directories
    os.makedirs('static/uploads/documents', exist_ok=True)
    os.makedirs('static/uploads/children', exist_ok=True)
    
    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(staff_bp, url_prefix='/api/staff')
    app.register_blueprint(parent_bp, url_prefix='/api/parent')
    
    # Initialize database tables
    with app.app_context():
        init_tables()
        create_default_admin()
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Endpoint not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'Internal server error'}), 500
    
    return app

def create_default_admin():
    from models import User
    # Check if admin exists, if not create one
    admin = User.get_user_by_email('admin@example.com')
    if not admin:
        User.create_user(
            name='Admin User',
            email='admin@example.com',
            password='password123',
            user_type='admin',
            phone='+1234567890'
        )
        print("Default admin created: admin@example.com / password123")

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)