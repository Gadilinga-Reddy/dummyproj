from flask import Blueprint, request, jsonify
from auth import jwt_required, get_jwt_identity
from models import mysql
from datetime import datetime

staff_bp = Blueprint('staff', __name__)

# -------------------- DASHBOARD --------------------
@staff_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def staff_dashboard():
    current_user = get_jwt_identity()
    if current_user['user_type'] != 'staff':
        return jsonify({'error': 'Unauthorized access'}), 403

    staff_id = current_user['id']
    conn = mysql.connection
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) FROM staff_assignments WHERE staff_id = %s AND status != "completed"', (staff_id,))
    assigned_tasks = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM staff_assignments WHERE staff_id = %s AND status = "completed"', (staff_id,))
    completed_tasks = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM home_visits WHERE staff_id = %s AND status = "scheduled"', (staff_id,))
    scheduled_visits = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM documents WHERE status = "pending"')
    pending_documents = cursor.fetchone()[0]

    cursor.execute('''
        SELECT sa.*, u.name as parent_name 
        FROM staff_assignments sa 
        JOIN users u ON sa.parent_id = u.id 
        WHERE sa.staff_id = %s 
        ORDER BY sa.created_at DESC 
        LIMIT 5
    ''', (staff_id,))
    recent_tasks = cursor.fetchall()

    tasks_list = []
    for task in recent_tasks:
        tasks_list.append({
            'id': task[0],
            'assignment_type': task[3],
            'description': task[4],
            'parent_name': task[8],
            'deadline': task[5].isoformat() if task[5] else None,
            'status': task[6]
        })

    return jsonify({
        'stats': {
            'assigned_tasks': assigned_tasks,
            'completed_tasks': completed_tasks,
            'scheduled_visits': scheduled_visits,
            'pending_documents': pending_documents
        },
        'recent_tasks': tasks_list
    }), 200


# -------------------- TASKS --------------------
@staff_bp.route('/tasks', methods=['GET'])
@jwt_required()
def get_tasks():
    current_user = get_jwt_identity()
    if current_user['user_type'] != 'staff':
        return jsonify({'error': 'Unauthorized access'}), 403

    staff_id = current_user['id']
    status_filter = request.args.get('status', 'all')
    conn = mysql.connection
    cursor = conn.cursor(dictionary=True)

    if status_filter == 'all':
        cursor.execute('''
            SELECT sa.*, u.name AS parent_name 
            FROM staff_assignments sa 
            JOIN users u ON sa.parent_id = u.id 
            WHERE sa.staff_id = %s 
            ORDER BY sa.deadline ASC
        ''', (staff_id,))
    else:
        cursor.execute('''
            SELECT sa.*, u.name AS parent_name 
            FROM staff_assignments sa 
            JOIN users u ON sa.parent_id = u.id 
            WHERE sa.staff_id = %s AND sa.status = %s 
            ORDER BY sa.deadline ASC
        ''', (staff_id, status_filter))

    tasks = cursor.fetchall()
    return jsonify({'tasks': tasks}), 200


# -------------------- UPDATE TASK --------------------
@staff_bp.route('/tasks/<int:task_id>/update', methods=['PUT'])
@jwt_required()
def update_task_status(task_id):
    current_user = get_jwt_identity()
    if current_user['user_type'] != 'staff':
        return jsonify({'error': 'Unauthorized access'}), 403

    data = request.get_json()
    status = data.get('status')
    notes = data.get('notes')

    if not status:
        return jsonify({'error': 'Status is required'}), 400

    conn = mysql.connection
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE staff_assignments 
        SET status = %s, notes = %s 
        WHERE id = %s AND staff_id = %s
    ''', (status, notes, task_id, current_user['id']))
    conn.commit()
    return jsonify({'message': 'Task status updated successfully'}), 200


# -------------------- HOME VISITS --------------------
@staff_bp.route('/visits', methods=['GET', 'POST'])
@jwt_required()
def manage_visits():
    current_user = get_jwt_identity()
    if current_user['user_type'] != 'staff':
        return jsonify({'error': 'Unauthorized access'}), 403

    conn = mysql.connection
    cursor = conn.cursor(dictionary=True)

    if request.method == 'GET':
        staff_id = current_user['id']
        status_filter = request.args.get('status', 'all')

        if status_filter == 'all':
            cursor.execute('''
                SELECT hv.*, u.name AS parent_name 
                FROM home_visits hv 
                JOIN users u ON hv.parent_id = u.id 
                WHERE hv.staff_id = %s 
                ORDER BY hv.visit_date ASC
            ''', (staff_id,))
        else:
            cursor.execute('''
                SELECT hv.*, u.name AS parent_name 
                FROM home_visits hv 
                JOIN users u ON hv.parent_id = u.id 
                WHERE hv.staff_id = %s AND hv.status = %s 
                ORDER BY hv.visit_date ASC
            ''', (staff_id, status_filter))

        visits = cursor.fetchall()
        return jsonify({'visits': visits}), 200

    elif request.method == 'POST':
        data = request.get_json()
        required_fields = ['parent_id', 'visit_date', 'purpose']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400

        cursor.execute('''
            INSERT INTO home_visits (parent_id, staff_id, visit_date, purpose)
            VALUES (%s, %s, %s, %s)
        ''', (data['parent_id'], current_user['id'], data['visit_date'], data['purpose']))
        conn.commit()
        return jsonify({'message': 'Visit scheduled successfully'}), 201


# -------------------- ASSIGNMENTS --------------------
@staff_bp.route('/assignments', methods=['GET'])
@jwt_required()
def get_assigned_parents():
    """
    Returns the list of parents assigned to the currently logged-in staff member.
    """
    current_user = get_jwt_identity()
    if current_user['user_type'] != 'staff':
        return jsonify({'error': 'Unauthorized access'}), 403

    staff_id = current_user['id']
    conn = mysql.connection
    cursor = conn.cursor(dictionary=True)

    cursor.execute('''
        SELECT DISTINCT u.id AS parent_id, u.name AS parent_name, u.email, u.phone
        FROM staff_assignments sa
        JOIN users u ON sa.parent_id = u.id
        WHERE sa.staff_id = %s
    ''', (staff_id,))

    assignments = cursor.fetchall()
    return jsonify({'assignments': assignments}), 200
