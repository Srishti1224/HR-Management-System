from flask import Blueprint, render_template, request, jsonify, send_file
from flask_login import login_required, current_user
from database.models import db, AttendanceRequest
from datetime import datetime
import csv
import io

attendance_bp = Blueprint('attendance', __name__)

@attendance_bp.route('/regularize')
@login_required
def regularize_page():
    return render_template('attendance/regularize.html')

@attendance_bp.route('/manage')
@login_required
def manage_page():
    if not current_user.is_admin():
        return jsonify({'error': 'Unauthorized'}), 403
    return render_template('attendance/manage.html')

# API Endpoints
@attendance_bp.route('/api/requests', methods=['GET', 'POST'])
@login_required
def attendance_requests():
    if request.method == 'POST':
        data = request.get_json()
        
        attendance_date = datetime.strptime(data['attendance_date'], '%Y-%m-%d').date()
        
        # Validate date
        if attendance_date >= datetime.now().date():
            return jsonify({'error': 'Cannot regularize future dates'}), 400
        
        # Check for existing request
        existing = AttendanceRequest.query.filter_by(
            employee_id=current_user.id,
            attendance_date=attendance_date
        ).first()
        
        if existing and existing.status == 'pending':
            return jsonify({'error': 'Request already exists for this date'}), 400
        
        att_request = AttendanceRequest(
            employee_id=current_user.id,
            attendance_date=attendance_date,
            original_status=data.get('original_status', 'absent'),
            requested_status=data.get('requested_status', 'present'),
            reason=data['reason']
        )
        
        db.session.add(att_request)
        db.session.commit()
        
        return jsonify({
            'message': 'Attendance request submitted successfully',
            'data': att_request.to_dict()
        }), 201
    
    # GET requests
    status = request.args.get('status')
    query = AttendanceRequest.query
    
    if not current_user.is_admin():
        query = query.filter_by(employee_id=current_user.id)
    
    if status:
        query = query.filter_by(status=status)
    
    requests = query.order_by(AttendanceRequest.created_at.desc()).all()
    return jsonify([req.to_dict() for req in requests])

@attendance_bp.route('/api/requests/<int:request_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def attendance_request_detail(request_id):
    att_req = AttendanceRequest.query.get_or_404(request_id)
    
    if request.method == 'GET':
        if not current_user.is_admin() and att_req.employee_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
        return jsonify(att_req.to_dict())
    
    elif request.method == 'PUT':
        if not current_user.is_admin():
            return jsonify({'error': 'Unauthorized'}), 403
        
        data = request.get_json()
        action = data.get('action')
        
        if action in ['approve', 'reject']:
            att_req.status = 'approved' if action == 'approve' else 'rejected'
            att_req.approved_by_id = current_user.id
            att_req.approval_date = datetime.now()
            att_req.comments = data.get('comments', '')
            
            db.session.commit()
            return jsonify({
                'message': f'Attendance request {action}d successfully',
                'data': att_req.to_dict()
            })
        
        return jsonify({'error': 'Invalid action'}), 400
    
    elif request.method == 'DELETE':
        if not current_user.is_admin() and att_req.employee_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        if att_req.status != 'pending':
            return jsonify({'error': 'Cannot delete non-pending requests'}), 400
        
        db.session.delete(att_req)
        db.session.commit()
        return jsonify({'message': 'Attendance request deleted successfully'})

@attendance_bp.route('/api/stats')
@login_required
def attendance_stats():
    if current_user.is_admin():
        total = AttendanceRequest.query.count()
        pending = AttendanceRequest.query.filter_by(status='pending').count()
        approved = AttendanceRequest.query.filter_by(status='approved').count()
        rejected = AttendanceRequest.query.filter_by(status='rejected').count()
    else:
        total = AttendanceRequest.query.filter_by(employee_id=current_user.id).count()
        pending = AttendanceRequest.query.filter_by(employee_id=current_user.id, status='pending').count()
        approved = AttendanceRequest.query.filter_by(employee_id=current_user.id, status='approved').count()
        rejected = AttendanceRequest.query.filter_by(employee_id=current_user.id, status='rejected').count()
    
    return jsonify({
        'total': total,
        'pending': pending,
        'approved': approved,
        'rejected': rejected
    })

@attendance_bp.route('/api/export')
@login_required
def export_attendance():
    query = AttendanceRequest.query
    if not current_user.is_admin():
        query = query.filter_by(employee_id=current_user.id)
    
    requests = query.all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Employee', 'Date', 'Original Status', 'Requested Status', 'Reason', 'Status', 'Approved By'])
    
    for req in requests:
        writer.writerow([
            req.id,
            req.employee.full_name,
            req.attendance_date,
            req.original_status,
            req.requested_status,
            req.reason,
            req.status,
            req.approved_by.full_name if req.approved_by else ''
        ])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'attendance_requests_{datetime.now().strftime("%Y%m%d")}.csv'
    )