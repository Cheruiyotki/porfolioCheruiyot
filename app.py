from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'   
 
ADMIN_USERNAME = "cheruiyot"
ADMIN_PASSWORD_HASH = generate_password_hash("kim4455")  

 
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Database setup
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with app.app_context():
        conn = get_db_connection()
        
        # Check if tables exist
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        table_names = [table['name'] for table in tables]
        
        # Projects table  
        if 'projects' not in table_names:
            conn.execute('''CREATE TABLE projects
                         (id INTEGER PRIMARY KEY AUTOINCREMENT,
                         title TEXT NOT NULL,
                         description TEXT NOT NULL,
                         image_url TEXT,
                         project_url TEXT NOT NULL,
                         code_url TEXT,
                         date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
            
            # Insert 6 sample projects  
            sample_projects = [
                ('Weather App', 'A weather application using OpenWeather API', '/static/images/weather-app.jpg', 'https://github.com/yourusername/weather-app', 'https://github.com/yourusername/weather-app'),
                ('Task Manager', 'Productivity app for managing daily tasks', '/static/images/task-manager.jpg', 'https://example.com/task-manager', 'https://github.com/yourusername/task-manager'),
                ('E-commerce Site', 'Online store with payment integration', '/static/images/ecommerce.jpg', 'https://example.com/store', 'https://github.com/yourusername/ecommerce'),
                ('Blog Platform', 'Content management system for bloggers', '/static/images/blog-platform.jpg', 'https://example.com/blog', 'https://github.com/yourusername/blog-platform'),
                ('Recipe Finder', 'Search and save your favorite recipes', '/static/images/recipe-finder.jpg', 'https://example.com/recipes', 'https://github.com/yourusername/recipe-finder'),
                ('Fitness Tracker', 'Track workouts and progress', '/static/images/fitness-tracker.jpg', 'https://example.com/fitness', 'https://github.com/yourusername/fitness-tracker')
            ]
            
            for project in sample_projects:
                conn.execute("INSERT INTO projects (title, description, image_url, project_url, code_url) VALUES (?, ?, ?, ?, ?)", project)
        
        # Testimonials table 
        if 'testimonials' not in table_names:
            conn.execute('''CREATE TABLE testimonials
                         (id INTEGER PRIMARY KEY AUTOINCREMENT,
                         name TEXT NOT NULL,
                         role TEXT NOT NULL,
                         content TEXT NOT NULL,
                         rating INTEGER NOT NULL DEFAULT 5 CHECK (rating BETWEEN 1 AND 5),
                         date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
            
            # sample testimonials with ratings
            conn.execute("INSERT INTO testimonials (name, role, content, rating) VALUES (?, ?, ?, ?)",
                        ('Jane Smith', 'Senior Developer at TechCorp', 'Excellent work on our e-commerce project!', 5))
            conn.execute("INSERT INTO testimonials (name, role, content, rating) VALUES (?, ?, ?, ?)",
                        ('Michael Ochieng', 'CTO at Fintech Kenya', 'Payment gateway integration saved us weeks of development time.', 5))
            conn.execute("INSERT INTO testimonials (name, role, content, rating) VALUES (?, ?, ?, ?)",
                        ('Amina Mohamed', 'Product Lead at AI Labs Africa', 'Transformed our AI project\'s user interface completely.', 4))
        else:
             
            columns = conn.execute("PRAGMA table_info(testimonials)").fetchall()
            column_names = [column[1] for column in columns]
            if 'rating' not in column_names:
                conn.execute("ALTER TABLE testimonials ADD COLUMN rating INTEGER NOT NULL DEFAULT 5")
                
                conn.execute("UPDATE testimonials SET rating = 5 WHERE rating IS NULL")
        
        # Messages table 
        if 'messages' not in table_names:
            conn.execute('''CREATE TABLE messages
                         (id INTEGER PRIMARY KEY AUTOINCREMENT,
                         name TEXT NOT NULL,
                         email TEXT NOT NULL,
                         message TEXT NOT NULL,
                         date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
            
        conn.commit()
        conn.close()
# Initialize database at app startup
with app.app_context():
    if os.path.exists('database.db'):
        os.remove('database.db')
    init_db()

# Main routes
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/projects')
def projects():
    conn = get_db_connection()
    projects = conn.execute('SELECT * FROM projects ORDER BY date_created DESC').fetchall()
    conn.close()
    return render_template('projects.html', projects=projects)

@app.route('/about')
def about():
    conn = get_db_connection()
    
    testimonials = conn.execute('SELECT name, role, content, rating FROM testimonials ORDER BY date_created DESC').fetchall()
    conn.close()
    return render_template('about.html', testimonials=testimonials)

@app.route('/submit-feedback', methods=['POST'])
def submit_feedback():
  
    name = request.form.get('name')
    role = request.form.get('role')
    message = request.form.get('message')
    rating = request.form.get('rating')
    
  
    if not name or not message or not rating:
        flash('Please fill in all required fields', 'error')
        return redirect(url_for('about'))
    
    # Insert into database
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO testimonials (name, role, content, rating) VALUES (?, ?, ?, ?)',
        (name, role, message, rating)
    )
    conn.commit()
    conn.close()
    
    flash('Thank you for your feedback!', 'success')
    return redirect(url_for('about'))

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        message = request.form['message']
        
        conn = get_db_connection()
        conn.execute("INSERT INTO messages (name, email, message) VALUES (?, ?, ?)",
                    (name, email, message))
        conn.commit()
        conn.close()
        
        return redirect(url_for('contact', success=True))
    
    success = request.args.get('success', False)
    return render_template('contact.html', success=success)

# Admin routes
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials', 'error')
    return render_template('admin/login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    return render_template('admin/admin.html')

# Update your admin_add_project route
@app.route('/admin/add_project', methods=['POST'])
def admin_add_project():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    title = request.form['title']
    description = request.form['description']
    project_url = request.form['project_url']
    code_url = request.form.get('code_url', '')
    
    
    image_url = ''
    if 'image' in request.files:
        file = request.files['image']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"project_{int(time.time())}_{file.filename}")
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image_url = f"/static/uploads/{filename}"
    
    conn = get_db_connection()
    conn.execute("INSERT INTO projects (title, description, image_url, project_url, code_url) VALUES (?, ?, ?, ?, ?)",
                (title, description, image_url or None, project_url, code_url or None))
    conn.commit()
    conn.close()
    
    flash('Project added successfully!', 'success')
    return redirect(url_for('admin_dashboard'))
@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)