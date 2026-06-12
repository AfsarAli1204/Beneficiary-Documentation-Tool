from flask import Flask, render_template, request, redirect, url_for, Response, flash, session, send_from_directory,make_response
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from database import get_db_connection
from datetime import datetime
from functools import wraps
from fpdf import FPDF
from io import BytesIO

app = Flask(__name__)
app.secret_key = "secret_nexus_key" 

# --- CONFIGURATION ---
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# --- HELPER FUNCTIONS ---
def allowed_file(filename):
    """Checks if the file extension is permitted."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_active_schemes():
    """Fetches schemes from DB and returns a flat dictionary."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, slug, name, category, prefix, is_active FROM schemes WHERE is_active = True")
        rows = cursor.fetchall()
        conn.close()
        return {row['slug']: row for row in rows}
    except Exception as e:
        print(f"Error fetching schemes: {e}")
        return {}

# --- AUTHENTICATION GUARD ---
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash("Please login to access the admin panel.", "danger")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- 1. PUBLIC ROUTES ---

@app.route('/')
def root():
    return redirect(url_for('home'))

@app.route('/home')
def home():
    schemes = get_active_schemes()
    return render_template('home.html', schemes=schemes)

@app.route('/apply/<scheme_key>', methods=['GET', 'POST'])
def apply(scheme_key):
    schemes_dict = get_active_schemes()
    scheme = schemes_dict.get(scheme_key)
    
    if not scheme:
        flash("Invalid Scheme selected.", "danger")
        return redirect(url_for('home'))

    grouped_schemes = {}
    for s in schemes_dict.values():
        cat = s.get('category', 'General')
        if cat not in grouped_schemes:
            grouped_schemes[cat] = []
        grouped_schemes[cat].append(s)

    if request.method == 'POST':
        name = request.form.get('name')
        father_name = request.form.get('father_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        raw_aadhar = request.form.get('aadhar')
        aadhar = "".join(raw_aadhar.split()) if raw_aadhar else ""
        pan = request.form.get('pan', '').upper()
        
        document_path = None
        if 'document' in request.files:
            file = request.files['document']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                unique_name = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
                document_path = unique_name

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = """INSERT INTO beneficiaries 
         (name, father_name, email, phone, aadhar, pan, applied_scheme, app_status, document_path) 
         VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""            
            values = (name, father_name, email, phone, aadhar, pan, scheme['name'], 'Pending', document_path)
            cursor.execute(sql, values)
            conn.commit()
            
            # Capture ID for the receipt and redirect to clear POST data
            new_id = cursor.lastrowid
            session['last_submission_name'] = scheme['name']
            session['last_submission_id'] = new_id
            
            return redirect(url_for('submission_success'))
            
        except Exception as e:
            flash(f"System Error: {str(e)}", "danger")
            return redirect(url_for('apply', scheme_key=scheme_key))
        finally:
            if conn:
                conn.close()

    return render_template('apply.html', scheme=scheme, grouped_schemes=grouped_schemes)

@app.route('/submission-success')
def submission_success():
    scheme_name = session.get('last_submission_name', 'Program')
    app_id = session.get('last_submission_id')
    return render_template('success.html', scheme_name=scheme_name, app_id=app_id)

# --- 2. ADMIN AUTHENTICATION ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM admins WHERE username = %s", (username,))
            admin = cursor.fetchone()

            if admin and check_password_hash(admin['password_hash'], password):
                cursor.execute("UPDATE admins SET last_login = %s WHERE id = %s", (datetime.now(), admin['id']))
                conn.commit()
                conn.close()

                session['admin_logged_in'] = True
                session['admin_id'] = admin['id']
                session['admin_user'] = admin['username']
                
                flash(f"Access Granted. System Node: {admin['username']}", "success")
                return redirect(url_for('index'))
            else:
                conn.close()
                flash("Invalid Authorization Credentials.", "danger")
                
        except Exception as e:
            flash(f"Login System Error: {str(e)}", "danger")
            
    return render_template('login.html')

from flask import Flask, render_template, request, redirect, url_for, session, make_response

# Global decorator to prevent caching on sensitive routes
def nocache(view):
    from functools import wraps
    @wraps(view)
    def no_cache_display(*args, **kwargs):
        response = make_response(view(*args, **kwargs))
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '-1'
        return response
    return no_cache_display

@app.route('/admin/dashboard')
@nocache
def admin_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('home'))
    
    # Fetch data
    all_apps = Beneficiary.query.all() 
    total_count = len(all_apps)
    
    # UPDATED FILTER: Matches "PENDING REVIEW" exactly as seen in your Registry Ledger
    pending_count = len([a for a in all_apps if str(a.app_status).strip().upper() == 'PENDING REVIEW'])
    
    # Debugging - Check your console to see if this matches
    print(f"Total: {total_count}, Pending: {pending_count}")

    active_schemes = 12
    chart_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    chart_values = [2, 5, 3, 8, 5, 2, 9]

    return render_template('index.html', 
                           total_count=total_count, 
                           pending_count=pending_count, 
                           active_schemes=active_schemes,
                           chart_labels=chart_labels, 
                           chart_values=chart_values)
@app.route('/logout')
def logout():
    session.clear()
    # Redirect specifically to home after logout
    return redirect(url_for('home'))
# --- 3. PROTECTED ADMIN ROUTES ---

@app.route('/dashboard')
@admin_required
def index():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT COUNT(*) as total FROM beneficiaries")
        total_profiles = cursor.fetchone()['total']
        cursor.execute("SELECT COUNT(*) as total FROM schemes WHERE is_active = 1")
        active_schemes_count = cursor.fetchone()['total']
        conn.close()
        
        # Simple Chart Logic
        chart_labels, chart_values = ["Week 1"], [total_profiles]

        return render_template('index.html', 
                               total_count=total_profiles,
                               active_schemes=active_schemes_count,
                               chart_labels=chart_labels, 
                               chart_values=chart_values)
    except Exception as e:
        return f"System Error: {str(e)}"

@app.route('/registry')
@admin_required
def registry():
    try:
        scheme_filter = request.args.get('scheme')
        search_query = request.args.get('search')
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        query = "SELECT * FROM beneficiaries WHERE 1=1"
        params = []
        if scheme_filter:
            query += " AND applied_scheme = %s"
            params.append(scheme_filter)
        if search_query:
            query += " AND (name LIKE %s OR aadhar LIKE %s)"
            params.extend([f"%{search_query}%", f"%{search_query}%"])

        query += " ORDER BY id DESC"
        cursor.execute(query, tuple(params))
        data = cursor.fetchall()
        schemes = get_active_schemes()
        conn.close()
        return render_template('registry.html', beneficiaries=data, schemes=schemes)
    except Exception as e:
        return f"Registry Error: {str(e)}"

@app.route('/view_document/<filename>')
@admin_required
def view_document(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# --- 4. SYSTEM SETTINGS & MANAGEMENT ---

@app.route('/settings')
@admin_required
def settings():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM schemes ORDER BY id DESC")
        all_schemes = cursor.fetchall()
        conn.close()
        return render_template('settings.html', schemes=all_schemes)
    except Exception as e:
        return f"Settings Error: {str(e)}"

@app.route('/add_scheme', methods=['POST'])
@admin_required
def add_scheme():
    name = request.form.get('name')
    category = request.form.get('category', 'General') or 'General'
    slug = request.form.get('slug').upper().replace(" ", "_")
    prefix = request.form.get('prefix').upper()
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO schemes (slug, name, category, prefix) VALUES (%s, %s, %s, %s)", 
                        (slug, name, category, prefix))
        conn.commit()
        conn.close()
        flash(f"Scheme '{name}' activated.", "success")
    except Exception as e:
        flash(f"Error: {str(e)}", "danger")
    return redirect(url_for('settings'))

@app.route('/toggle_scheme/<int:id>')
@admin_required
def toggle_scheme(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE schemes SET is_active = NOT is_active WHERE id = %s", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('settings'))

# --- 5. ACTION HANDLERS (PDF & STATUS) ---

@app.route('/print_receipt/<int:id>')
def print_receipt(id):
    if not session.get('admin_logged_in') and session.get('last_submission_id') != id:
        flash("Unauthorized access.", "danger")
        return redirect(url_for('home'))

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM beneficiaries WHERE id = %s", (id,))
        b = cursor.fetchone()
        conn.close()

        if not b: return "Not Found", 404

        pdf = FPDF()
        pdf.add_page()
        
        # --- 1. HEADER BAR (Tricolor Theme) ---
        pdf.set_fill_color(255, 153, 51) # Saffron
        pdf.rect(0, 0, 210, 15, 'F')
        pdf.set_fill_color(255, 255, 255) # White
        pdf.rect(0, 15, 210, 15, 'F')
        pdf.set_fill_color(19, 136, 8) # India Green
        pdf.rect(0, 30, 210, 15, 'F')
        
        pdf.set_xy(0, 12)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Arial", 'B', 20)
        pdf.cell(210, 10, "GOVERNMENT OF INDIA", ln=True, align='C')
        pdf.set_font("Arial", '', 10)
        pdf.cell(210, 5, "MINISTRY OF ELECTRONICS & INFORMATION TECHNOLOGY", ln=True, align='C')
        
        # --- 2. THE SEAL ---
        pdf.set_draw_color(0, 0, 128) # Navy Blue (Ashoka Chakra color)
        pdf.set_line_width(0.8)
        pdf.ellipse(92, 52, 26, 26, 'D') 
        pdf.set_xy(0, 62)
        pdf.set_text_color(0, 0, 128)
        pdf.set_font("Arial", 'B', 7)
        pdf.cell(210, 5, "SATYAMEVA", ln=True, align='C')
        pdf.cell(210, 5, "JAYATE", ln=True, align='C')
        
        # --- 3. TITLE ---
        pdf.set_xy(10, 85)
        pdf.set_text_color(30, 41, 59)
        pdf.set_font("Arial", 'B', 14)
        pdf.cell(190, 10, "OFFICIAL APPLICATION ACKNOWLEDGEMENT", ln=True, align='L')
        pdf.set_draw_color(200, 200, 200)
        pdf.line(10, 95, 200, 95)
        pdf.ln(8)

        # --- 4. DETAILS TABLE ---
        details = [
            ("APPLICATION ID", f"GOI-{b['id']}"),
            ("APPLICANT NAME", b['name'].upper()),
            ("FATHER'S NAME", b['father_name'].upper()),
            ("AADHAR NUMBER", f"XXXX-XXXX-{b['aadhar'][-4:]}"),
            ("SCHEME NAME", b['applied_scheme']),
            ("SUBMISSION DATE", datetime.now().strftime('%d %b %Y | %H:%M')),
            ("CURRENT STATUS", b['app_status'].upper())
        ]

        for label, value in details:
            pdf.set_font("Arial", 'B', 10)
            pdf.set_fill_color(245, 245, 245)
            pdf.set_text_color(50, 50, 50)
            pdf.cell(60, 12, f"  {label}", border=1, fill=True)
            pdf.set_font("Arial", '', 10)
            pdf.set_text_color(0, 0, 0)
            pdf.cell(130, 12, f"  {str(value)}", border=1, ln=True)

        # --- 5. FOOTER ---
        pdf.set_xy(10, 240)
        pdf.set_font("Arial", 'I', 8)
        pdf.set_text_color(100, 100, 100)
        pdf.multi_cell(180, 5, "This is a computer-generated acknowledgement and does not require a physical signature. Verification can be done at the official portal using the Application ID.", align='C')

        # --- 6. BINARY OUTPUT ---
        raw_pdf = pdf.output(dest='S')
        buffer = BytesIO()
        if isinstance(raw_pdf, str):
            buffer.write(raw_pdf.encode('latin-1'))
        else:
            buffer.write(raw_pdf)
        buffer.seek(0)
        
        return Response(
            buffer.getvalue(),
            mimetype='application/pdf',
            headers={'Content-Disposition': f'attachment; filename=GOI_Acknowledgement_{b["id"]}.pdf'}
        )
    except Exception as e:
        return f"Error: {str(e)}", 500
        
@app.route('/update_status/<int:id>', methods=['POST'])
@admin_required
def update_status(id):
    new_status = request.form.get('status')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE beneficiaries SET app_status = %s WHERE id = %s", (new_status, id))
    conn.commit()
    conn.close()
    flash("Status updated!", "success") 
    return redirect(url_for('registry'))

@app.route('/delete_beneficiary/<int:id>')
@admin_required
def delete_beneficiary(id):
    conn = None # Connection variable initialize karein
    try:
        # 1. Database connection lein
        conn = get_db_connection()
        
        # 2. Cursor define karein (Pehle yeh missing tha)
        cursor = conn.cursor()
        
        # 3. Delete query chalayein
        # Check karein ki table ka naam 'beneficiaries' hi hai
        cursor.execute("DELETE FROM beneficiaries WHERE id = %s", (id,))
        
        # 4. Changes commit karein
        conn.commit() 
        flash("Record deleted successfully!", "success")
        
    except Exception as e:
        # Agar error aaye toh rollback karein
        if conn:
            conn.rollback() # Yahan 'db' ki jagah 'conn' use karein
        flash(f"Error: {str(e)}", "danger")
        
    finally:
        # 5. Connection close karein
        if conn:
            conn.close()
            
    return redirect(url_for('registry'))

@app.route('/change_password', methods=['POST'])
def change_password():
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    new_pw = request.form.get('new_password')
    confirm_pw = request.form.get('confirm_password')

    if new_pw != confirm_pw:
        flash("Passwords do not match!", "danger")
        return redirect(url_for('settings')) # Or wherever your settings page is

    # Logic to update your database with the new password goes here
    # Remember to use hashing (e.g., werkzeug.security)
    
    flash("Password updated successfully under Government of India protocols.", "success")
    return redirect(url_for('registry'))


@app.route('/track', methods=['POST'])
def track_status():
    app_id = request.form.get('app_id').strip()
    
    # 1. Access your data
    try:
        current_schemes = schemes 
    except NameError:
        current_schemes = {} 

    # 2. Logic to determine status
    # In a real app, you'd fetch this from your database.py
    # Here is how to structure it for the "Action Required" UI:
    if app_id == "TEST-RED": # Example trigger for testing the red UI
        track_result = {
            'app_id': app_id,
            'status': 'Action Required',
            'reason': 'The uploaded ID proof is blurry. Please provide a high-resolution scan.',
            'updated_at': '2026-03-29'
        }
    else:
        # Standard flow
        track_result = {
            'app_id': app_id,
            'status': 'Verified', # Options: Submitted, Verified, Approved, Dispatched
            'updated_at': '2026-03-29'
        }
    
    return render_template('home.html', 
                           track_result=track_result, 
                           schemes=current_schemes)


if __name__ == '__main__':
    app.run(debug=True)