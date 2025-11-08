from flask import Blueprint, request, jsonify
from auth import jwt_required, get_jwt_identity
from models import AdoptionApplication, Document, HomeVisit, Child
import os
from werkzeug.utils import secure_filename

parent_bp = Blueprint('parent', __name__)

@parent_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def parent_dashboard():
    try:
        current_user = get_jwt_identity()
        if current_user['user_type'] != 'parent':
            return jsonify({'error': 'Unauthorized access'}), 403
        
        parent_id = current_user['id']
        
        conn = mysql.connection
        cursor = conn.cursor()
        
        # Get application status
        cursor.execute('''
            SELECT status, COUNT(*) 
            FROM adoption_applications 
            WHERE parent_id = %s 
            GROUP BY status
        ''', (parent_id,))
        application_stats = cursor.fetchall()
        
        # Get document status
        cursor.execute('''
            SELECT status, COUNT(*) 
            FROM documents 
            WHERE parent_id = %s 
            GROUP BY status
        ''', (parent_id,))
        document_stats = cursor.fetchall()
        
        # Get scheduled visits
        cursor.execute('''
            SELECT COUNT(*) 
            FROM home_visits 
            WHERE parent_id = %s AND status = 'scheduled'
        ''', (parent_id,))
        scheduled_visits = cursor.fetchone()[0]
        
        stats = {
            'applications_pending': 0,
            'applications_approved': 0,
            'documents_pending': 0,
            'documents_verified': 0,
            'scheduled_visits': scheduled_visits
        }
        
        for status, count in application_stats:
            if status == 'pending':
                stats['applications_pending'] = count
            elif status == 'approved':
                stats['applications_approved'] = count
        
        for status, count in document_stats:
            if status == 'pending':
                stats['documents_pending'] = count
            elif status == 'verified':
                stats['documents_verified'] = count
        
        return jsonify({'stats': stats}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@parent_bp.route('/children/available', methods=['GET'])
@jwt_required()
def get_available_children():
    try:
        current_user = get_jwt_identity()
        if current_user['user_type'] != 'parent':
            return jsonify({'error': 'Unauthorized access'}), 403
        
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM children WHERE status = "available" ORDER BY created_at DESC')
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
                'photo_url': child[7]
            })
        
        return jsonify({'children': children_list}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@parent_bp.route('/apply', methods=['POST'])
@jwt_required()
def apply_for_adoption():
    try:
        current_user = get_jwt_identity()
        if current_user['user_type'] != 'parent':
            return jsonify({'error': 'Unauthorized access'}), 403
        
        data = request.get_json()
        child_id = data.get('child_id')
        notes = data.get('notes')
        
        if not child_id:
            return jsonify({'error': 'Child ID is required'}), 400
        
        # Check if child is available
        conn = mysql.connection
        cursor = conn.cursor()
        cursor.execute('SELECT status FROM children WHERE id = %s', (child_id,))
        child = cursor.fetchone()
        
        if not child:
            return jsonify({'error': 'Child not found'}), 404
        
        if child[0] != 'available':
            return jsonify({'error': 'Child is not available for adoption'}), 400
        
        # Create application
        application_id = AdoptionApplication.create_application(
            parent_id=current_user['id'],
            child_id=child_id,
            notes=notes
        )
        
        # Update child status to pending
        cursor.execute('UPDATE children SET status = "pending" WHERE id = %s', (child_id,))
        conn.commit()
        
        return jsonify({
            'message': 'Application submitted successfully',
            'application_id': application_id
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@parent_bp.route('/documents', methods=['GET', 'POST'])
@jwt_required()
def manage_documents():
    try:
        current_user = get_jwt_identity()
        if current_user['user_type'] != 'parent':
            return jsonify({'error': 'Unauthorized access'}), 403
        
        parent_id = current_user['id']
        
        if request.method == 'GET':
            conn = mysql.connection
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM documents 
                WHERE parent_id = %s 
                ORDER BY submitted_date DESC
            ''', (parent_id,))
            
            documents = cursor.fetchall()
            
            documents_list = []
            for doc in documents:
                documents_list.append({
                    'id': doc[0],
                    'document_type': doc[2],
                    'file_name': doc[3],
                    'status': doc[5],
                    'submitted_date': doc[6].isoformat() if doc[6] else None,
                    'verified_date': doc[8].isoformat() if doc[8] else None,
                    'notes': doc[9]
                })
            
            return jsonify({'documents': documents_list}), 200
        
        elif request.method == 'POST':
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            document_type = request.form.get('document_type')
            
            if not document_type:
                return jsonify({'error': 'Document type is required'}), 400
            
            if file.filename == '':
                return jsonify({'error': 'No file selected'}), 400
            
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file_path = os.path.join('static/uploads/documents', filename)
                file.save(file_path)
                
                conn = mysql.connection
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO documents (parent_id, document_type, file_name, file_path, submitted_date)
                    VALUES (%s, %s, %s, %s, %s)
                ''', (parent_id, document_type, filename, file_path, datetime.now().date()))
                
                conn.commit()
                
                return jsonify({'message': 'Document uploaded successfully'}), 201
            else:
                return jsonify({'error': 'Invalid file type'}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def calculate_age(dob):
    if not dob:
        return 0
    today = datetime.now().date()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))