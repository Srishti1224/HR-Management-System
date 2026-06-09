from flask import Flask, render_template, redirect, url_for, flash
from flask_login import LoginManager, login_required, current_user
from config import Config
from database.models import db, User

def create_app():
    """Application factory"""
    app = Flask(__name__)
    app.config.from_object(Config)
    Config.init_app(app)
    
    # Initialize extensions
    db.init_app(app)
    
    # Setup Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Register blueprints
    from routes.auth import auth_bp
    from routes.leave import leave_bp
    from routes.training import training_bp
    from routes.attendance import attendance_bp
    from routes.analytics import analytics_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(leave_bp, url_prefix='/leave')
    app.register_blueprint(training_bp, url_prefix='/training')
    app.register_blueprint(attendance_bp, url_prefix='/attendance')
    app.register_blueprint(analytics_bp, url_prefix='/analytics')
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    # Routes
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.is_admin():
                return redirect(url_for('dashboard_admin'))
            return redirect(url_for('dashboard_employee'))
        return redirect(url_for('auth.login'))
    
    @app.route('/dashboard/employee')
    @login_required
    def dashboard_employee():
        if current_user.is_admin():
            return redirect(url_for('dashboard_admin'))
        return render_template('employee_dashboard.html', user=current_user)
    
    @app.route('/dashboard/admin')
    @login_required
    def dashboard_admin():
        if not current_user.is_admin():
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('dashboard_employee'))
        return render_template('admin_dashboard.html', user=current_user)
    
    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5000)