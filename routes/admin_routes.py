from flask import Blueprint, request, jsonify
from auth import jwt_required, get_jwt_identity
from models import User, Child, AdoptionApplication, Document, HomeVisit, StaffAssignment
import os
from werkzeug.utils import secure_filename
from datetime import datetime

admin_bp = Blueprint('admin', __name__)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx'}

@admin_bp.route('/dashboard/stats', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    try:
        current_user = get_jwt_identity()
        if current_user['user_type'] != 'admin':
            return jsonify({'error': 'Unauthorized access'}), 403
        
        # Get statistics
        conn = mysql.connection
        cursor = conn.cursor()
        
        # Total children
        cursor.execute('SELECT COUNT(*) FROM children')
        total_children = cursor.fetchone()[0]
        
        # Adopted children
        cursor.execute('SELECT COUNT(*) FROM children WHERE status = "adopted"')
        adopted_children = cursor.fetchone()[0]
        
        # Verified parents
        cursor.execute('SELECT COUNT(*) FROM users WHERE user_type = "parent" AND status = "verified"')
        verified_parents = cursor.fetchone()[0]
        
        # Pending documents
        cursor.execute('SELECT COUNT(*) FROM documents WHERE status = "pending"')
        pending_documents = cursor.fetchone()[0]
        
        # Pending applications
        cursor.execute('SELECT COUNT(*) FROM adoption_applications WHERE status = "pending"')
        pending_applications = cursor.fetchone()[0]
        
        # Total staff
        cursor.execute('SELECT COUNT(*) FROM users WHERE user_type = "staff"')
        total_staff = cursor.fetchone()[0]
        
        return jsonify({
            'stats': {
                'total_children': total_children,
                'adopted_children': adopted_children,
                'verified_parents': verified_parents,
                'pending_documents': pending_documents,
                'pending_applications': pending_applications,
                'total_staff': total_staff
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/children', methods=['GET', 'POST'])
@jwt_required()
def manage_children():
    try:
        current_user = get_jwt_identity()
        if current_user['user_type'] != 'admin':
            return jsonify({'error': 'Unauthorized access'}), 403
        
        if request.method == 'GET':
            # Get all children with optional filters
            status_filter = request.args.get('status', 'all')
            
            conn = mysql.connection
            cursor = conn.cursor()
            
            if status_filter == 'all':
                cursor.execute('SELECT * FROM children ORDER BY created_at DESC')
            else:
                cursor.execute('SELECT * FROM children WHERE status = %s ORDER BY created_at DESC', (status_filter,))
            
            children = cursor.fetchall()
            
            children_list = []
            for child in children:
                children_list.append({
                    'id': child[0],
                    'name': child[1],
                    'date_of_birth': child[2].isoformat() if child[2] else None,
                    'age': calculate_age(child[2]),
                    'gender': child[3],
                    'background': child[4],
                    'special_needs': child[5],
                    'status': child[6],
                    'photo_url': child[7],
                    'joined_date': child[8].isoformat() if child[8] else None,
                    'adopted_date': child[9].isoformat() if child[9] else None
                })
            
            return jsonify({'children': children_list}), 200
        
        elif request.method == 'POST':
            # Add new child
            data = request.get_json()
            
            required_fields = ['name', 'date_of_birth', 'gender']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({'error': f'{field} is required'}), 400
            
            child_id = Child.create_child(
                name=data['name'],
                date_of_birth=data['date_of_birth'],
                gender=data['gender'],
                background=data.get('background'),
                special_needs=data.get('special_needs'),
                photo_url=data.get('photo_url'),
                joined_date=data.get('joined_date')
            )
            
            return jsonify({
                'message': 'Child added successfully',
                'child_id': child_id
            }), 201
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/parents', methods=['GET'])
@jwt_required()
def get_parents():
    try:
        current_user = get_jwt_identity()
        if current_user['user_type'] != 'admin':
            return jsonify({'error': 'Unauthorized access'}), 403
        
        status_filter = request.args.get('status', 'all')
        
        conn = mysql.connection
        cursor = conn.cursor()
        
        if status_filter == 'all':
            cursor.execute('''
                SELECT u.*, COUNT(a.id) as application_count 
                FROM users u 
                LEFT JOIN adoption_applications a ON u.id = a.parent_id 
                WHERE u.user_type = 'parent' 
                GROUP BY u.id 
                ORDER BY u.created_at DESC
            ''')
        else:
            cursor.execute('''
                SELECT u.*, COUNT(a.id) as application_count 
                FROM users u 
                LEFT JOIN adoption_applications a ON u.id = a.parent_id 
                WHERE u.user_type = 'parent' AND u.status = %s 
                GROUP BY u.id 
                ORDER BY u.created_at DESC
            ''', (status_filter,))
        
        parents = cursor.fetchall()
        
        parents_list = []
        for parent in parents:
            parents_list.append({
                'id': parent[0],
                'name': parent[1],
                'email': parent[2],
                'phone': parent[5],
                'carings_id': parent[6],
                'address': parent[7],
                'status': parent[8],
                'application_count': parent[10] or 0,
                'created_at': parent[9].isoformat() if parent[9] else None
            })
        
        return jsonify({'parents': parents_list}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/staff', methods=['GET', 'POST'])
@jwt_required()
def manage_staff():
    try:
        current_user = get_jwt_identity()
        if current_user['user_type'] != 'admin':
            return jsonify({'error': 'Unauthorized access'}), 403
        
        if request.method == 'GET':
            conn = mysql.connection
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE user_type = "staff" ORDER BY created_at DESC')
            staff_members = cursor.fetchall()
            
            staff_list = []
            for staff in staff_members:
                # Count active assignments
                cursor.execute('SELECT COUNT(*) FROM staff_assignments WHERE staff_id = %s AND status != "completed"', (staff[0],))
                active_cases = cursor.fetchone()[0]
                
                staff_list.append({
                    'id': staff[0],
                    'name': staff[1],
                    'email': staff[2],
                    'phone': staff[5],
                    'status': staff[8],
                    'active_cases': active_cases,
                    'created_at': staff[9].isoformat() if staff[9] else None
                })
            
            return jsonify({'staff': staff_list}), 200
        
        elif request.method == 'POST':
            data = request.get_json()
            
            # Create staff account
            staff_id = User.create_user(
                name=data['name'],
                email=data['email'],
                password='default123',  # Default password, should be changed
                user_type='staff',
                phone=data.get('phone')
            )
            
            return jsonify({
                'message': 'Staff member added successfully',
                'staff_id': staff_id
            }), 201
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def calculate_age(dob):
    if not dob:
        return 0
    today = datetime.now().date()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))