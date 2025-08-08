from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import json
import datetime
from typing import Dict, List, Optional
import os
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = 'perplexity_college_secret_key_2025'

# User authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Admin required decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        if session.get('user_role') != 'admin':
            flash('Admin access required for this page.', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

class Student:
    def __init__(self, student_id: str, name: str, email: str, phone: str, 
                 department: str, year: int, enrollment_date: str):
        self.student_id = student_id
        self.name = name
        self.email = email
        self.phone = phone
        self.department = department
        self.year = year
        self.enrollment_date = enrollment_date
        self.exam_results = {}
    
    def to_dict(self):
        return {
            'student_id': self.student_id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'department': self.department,
            'year': self.year,
            'enrollment_date': self.enrollment_date,
            'exam_results': self.exam_results
        }
    
    @classmethod
    def from_dict(cls, data):
        student = cls(
            data['student_id'], data['name'], data['email'],
            data['phone'], data['department'], data['year'],
            data['enrollment_date']
        )
        student.exam_results = data.get('exam_results', {})
        return student

class ExamResult:
    def __init__(self, exam_id: str, subject: str, exam_date: str, 
                 max_marks: float, obtained_marks: float):
        self.exam_id = exam_id
        self.subject = subject
        self.exam_date = exam_date
        self.max_marks = max_marks
        self.obtained_marks = obtained_marks
        self.percentage = (obtained_marks / max_marks) * 100
        self.grade = self._calculate_grade()
    
    def _calculate_grade(self):
        if self.percentage >= 90:
            return 'A+'
        elif self.percentage >= 80:
            return 'A'
        elif self.percentage >= 70:
            return 'B+'
        elif self.percentage >= 60:
            return 'B'
        elif self.percentage >= 50:
            return 'C'
        elif self.percentage >= 40:
            return 'D'
        else:
            return 'F'
    
    def to_dict(self):
        return {
            'exam_id': self.exam_id,
            'subject': self.subject,
            'exam_date': self.exam_date,
            'max_marks': self.max_marks,
            'obtained_marks': self.obtained_marks,
            'percentage': self.percentage,
            'grade': self.grade
        }

class PerplexityCollegeSystem:
    def __init__(self, data_file='perplexity_college_data.json', users_file='users.json'):
        self.data_file = data_file
        self.users_file = users_file
        self.students = {}
        self.users = {}
        self.load_data()
        self.load_users()
    
    def load_data(self):
        try:
            with open(self.data_file, 'r') as f:
                data = json.load(f)
                for student_id, student_data in data.items():
                    self.students[student_id] = Student.from_dict(student_data)
        except FileNotFoundError:
            self.students = {}
    
    def save_data(self):
        data = {}
        for student_id, student in self.students.items():
            data[student_id] = student.to_dict()
        
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_users(self):
        try:
            with open(self.users_file, 'r') as f:
                self.users = json.load(f)
        except FileNotFoundError:
            # Create default admin user
            self.users = {
                'admin': {
                    'password': generate_password_hash('admin123'),
                    'role': 'admin',
                    'name': 'System Administrator',
                    'email': 'admin@perplexity.edu'
                },
                'faculty': {
                    'password': generate_password_hash('faculty123'),
                    'role': 'faculty',
                    'name': 'Faculty Member',
                    'email': 'faculty@perplexity.edu'
                }
            }
            self.save_users()
    
    def save_users(self):
        with open(self.users_file, 'w') as f:
            json.dump(self.users, f, indent=2)
    
    def authenticate_user(self, username: str, password: str):
        if username in self.users:
            if check_password_hash(self.users[username]['password'], password):
                return self.users[username]
        return None
    
    def add_user(self, username: str, password: str, role: str, name: str, email: str):
        if username in self.users:
            return False, "Username already exists!"
        
        self.users[username] = {
            'password': generate_password_hash(password),
            'role': role,
            'name': name,
            'email': email
        }
        self.save_users()
        return True, f"User {username} created successfully!"
    
    def add_student(self, student_id: str, name: str, email: str, phone: str, 
                   department: str, year: int):
        if student_id in self.students:
            return False, f"Student with ID {student_id} already exists!"
        
        enrollment_date = datetime.datetime.now().strftime("%Y-%m-%d")
        student = Student(student_id, name, email, phone, department, year, enrollment_date)
        self.students[student_id] = student
        self.save_data()
        return True, f"Student {name} added successfully with ID: {student_id}"
    
    def add_exam_result(self, student_id: str, exam_id: str, subject: str, 
                       exam_date: str, max_marks: float, obtained_marks: float):
        if student_id not in self.students:
            return False, f"Student with ID {student_id} not found!"
        
        if obtained_marks > max_marks:
            return False, "Obtained marks cannot be greater than maximum marks!"
        
        exam_result = ExamResult(exam_id, subject, exam_date, max_marks, obtained_marks)
        self.students[student_id].exam_results[exam_id] = exam_result.to_dict()
        self.save_data()
        return True, f"Exam result added successfully for student {student_id}"
    
    def get_student(self, student_id: str):
        return self.students.get(student_id)
    
    def get_all_students(self):
        return list(self.students.values())
    
    def search_students(self, keyword: str):
        found_students = []
        keyword = keyword.lower()
        
        for student in self.students.values():
            if (keyword in student.name.lower() or 
                keyword in student.department.lower() or 
                keyword in student.student_id.lower()):
                found_students.append(student)
        
        return found_students

# Initialize the college system
college_system = PerplexityCollegeSystem()

# Authentication Routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = college_system.authenticate_user(username, password)
        if user:
            session['logged_in'] = True
            session['username'] = username
            session['user_role'] = user['role']
            session['user_name'] = user['name']
            flash(f'Welcome back, {user["name"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    total_students = len(college_system.get_all_students())
    total_exams = sum(len(student.exam_results) for student in college_system.get_all_students())
    
    return render_template('dashboard.html', 
                         total_students=total_students, 
                         total_exams=total_exams)

# Protected Routes
@app.route('/')
def index():
    if 'logged_in' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/add_student', methods=['GET', 'POST'])
@admin_required
def add_student():
    if request.method == 'POST':
        student_id = request.form['student_id']
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        department = request.form['department']
        year = int(request.form['year'])
        
        success, message = college_system.add_student(student_id, name, email, phone, department, year)
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
        
        return redirect(url_for('add_student'))
    
    return render_template('add_student.html')

@app.route('/add_exam_result', methods=['GET', 'POST'])
@login_required
def add_exam_result():
    if request.method == 'POST':
        student_id = request.form['student_id']
        exam_id = request.form['exam_id']
        subject = request.form['subject']
        exam_date = request.form['exam_date']
        
        # Handle custom max marks
        max_marks = request.form.get('custom_max_marks') or request.form.get('max_marks')
        max_marks = float(max_marks)
        
        obtained_marks = float(request.form['obtained_marks'])
        
        success, message = college_system.add_exam_result(
            student_id, exam_id, subject, exam_date, max_marks, obtained_marks
        )
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
        
        return redirect(url_for('add_exam_result'))
    
    students = college_system.get_all_students()
    return render_template('add_exam_result.html', students=students)

@app.route('/view_student/<student_id>')
@login_required
def view_student(student_id):
    student = college_system.get_student(student_id)
    if not student:
        flash(f"Student with ID {student_id} not found!", 'error')
        return redirect(url_for('list_students'))
    
    return render_template('view_student.html', student=student)

@app.route('/report_card/<student_id>')
@login_required
def report_card(student_id):
    student = college_system.get_student(student_id)
    if not student:
        flash(f"Student with ID {student_id} not found!", 'error')
        return redirect(url_for('list_students'))
    
    if not student.exam_results:
        flash("No exam results available for report card generation.", 'error')
        return redirect(url_for('view_student', student_id=student_id))
    
    # Calculate overall performance
    total_marks = sum(result['obtained_marks'] for result in student.exam_results.values())
    total_max_marks = sum(result['max_marks'] for result in student.exam_results.values())
    overall_percentage = (total_marks / total_max_marks) * 100
    
    return render_template('report_card.html', student=student, 
                         total_marks=total_marks, total_max_marks=total_max_marks,
                         overall_percentage=overall_percentage)

@app.route('/list_students')
@login_required
def list_students():
    students = college_system.get_all_students()
    return render_template('list_students.html', students=students)

@app.route('/search_students', methods=['GET', 'POST'])
@login_required
def search_students():
    students = []
    keyword = ""
    
    if request.method == 'POST':
        keyword = request.form['keyword']
        students = college_system.search_students(keyword)
    
    return render_template('search_students.html', students=students, keyword=keyword)

@app.route('/manage_users')
@admin_required
def manage_users():
    return render_template('manage_users.html', users=college_system.users)

@app.route('/add_user', methods=['GET', 'POST'])
@admin_required
def add_user():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        name = request.form['name']
        email = request.form['email']
        
        success, message = college_system.add_user(username, password, role, name, email)
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
        
        return redirect(url_for('manage_users'))
    
    return render_template('add_user.html')

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    if not os.path.exists('templates'):
        os.makedirs('templates')
    
    app.run(debug=True, host='0.0.0.0', port=5000)
