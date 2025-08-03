
# from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
# from werkzeug.utils import secure_filename
# from werkzeug.security import generate_password_hash, check_password_hash
# from datetime import datetime
# from random import randint
# import sqlite3, os

# app = Flask(__name__)
# app.secret_key = 'your_secret_key'
# DB_PATH = 'database.db'
# UPLOAD_FOLDER = 'static/uploads'
# ALLOWED_EXTENSIONS = {'mp4'}
# app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# # Used for signup and password reset OTP flows.
# otp_sessions = {}


# # ------------------------------------------------------------------
# # DB Helpers
# # ------------------------------------------------------------------
# def get_db():
#     conn = sqlite3.connect(DB_PATH)
#     conn.row_factory = sqlite3.Row
#     return conn
# def generate_otp(length=6):
#     """Generate a random numeric OTP of specified length."""
#     from random import randint
#     return ''.join([str(randint(0, 9)) for _ in range(length)])


# def allowed_file(filename):
#     return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# def migrate_users_add_is_blocked():
#     if users_table_has_column('is_blocked'):
#         return  # Column already exists, nothing to do

#     conn = get_db()
#     cur = conn.cursor()
#     cur.execute("ALTER TABLE users ADD COLUMN is_blocked INTEGER DEFAULT 0")
#     conn.commit()
#     conn.close()
#     print("[MIGRATION] Added is_blocked column to users table.")


# def users_table_has_column(col_name: str) -> bool:
#     """Check if 'users' table contains a given column."""
#     conn = get_db()
#     try:
#         cur = conn.execute("PRAGMA table_info(users)")
#         cols = [row['name'] for row in cur.fetchall()]
#         return col_name in cols
#     finally:
#         conn.close()


# def migrate_users_add_mobile():
#     """
#     If the existing users table lacks `mobile`, add it.
#     If old table has `email`, we'll *attempt* to move those values into mobile
#     **ONLY IF** they look numeric; otherwise leave NULL.
#     """
#     if users_table_has_column('mobile'):
#         return  # Already migrated.

#     conn = get_db()
#     cur = conn.cursor()

#     # Add the column (SQLite allows adding columns; UNIQUE constraint can't be added this way reliably, so skip it.)
#     cur.execute("ALTER TABLE users ADD COLUMN mobile TEXT")

#     # Try migrating: if old schema had an 'email' column and you actually stored mobile there,
#     # copy numeric-looking email values into mobile.
#     try:
#         # See if 'email' column exists (legacy)
#         cur.execute("PRAGMA table_info(users)")
#         cols = [row['name'] for row in cur.fetchall()]
#         has_email = 'email' in cols
#         if has_email:
#             # Copy numeric subset of email into mobile if they look like a phone number
#             # e.g. stored "+911234567890" or "9876543210"
#             cur.execute("SELECT id, email FROM users")
#             rows = cur.fetchall()
#             for rid, email_val in rows:
#                 if email_val and email_val.replace('+', '').replace('-', '').isdigit():
#                     cur.execute("UPDATE users SET mobile = ? WHERE id = ?", (email_val, rid))
#     except Exception as e:
#         print("[MIGRATION WARNING] Could not migrate email->mobile:", e)

#     conn.commit()
#     conn.close()
#     print("[MIGRATION] Added mobile column to users table.")


# # ------------------------------------------------------------------
# # ROUTES
# # ------------------------------------------------------------------

# @app.route('/')
# def index():
#     db = get_db()
#     site_title_row = db.execute("SELECT value FROM settings WHERE key = 'site_title'").fetchone()
#     site_title = site_title_row['value'] if site_title_row else '🏇 Bangalore Race Club'

#     selected_country = request.args.get('country', 'All')
#     user_logged_in = 'user_mobile' in session

#     if selected_country == 'All':
#         highlights = db.execute("SELECT * FROM highlights ORDER BY id DESC").fetchall()
#         streams = db.execute("SELECT * FROM streams WHERE visible=1").fetchall() if user_logged_in else []
#     else:
#         highlights = db.execute(
#             "SELECT * FROM highlights WHERE country = ? ORDER BY id DESC",
#             (selected_country,)
#         ).fetchall()
#         streams = db.execute(
#             "SELECT * FROM streams WHERE visible=1 AND country = ?",
#             (selected_country,)
#         ).fetchall() if user_logged_in else []

#     countries = db.execute("SELECT DISTINCT country FROM streams").fetchall()

#     # 🎯 Add random streams for homepage top display
#     import random
#     random_streams = random.sample(streams, min(2, len(streams))) if user_logged_in else []

#     return render_template(
#         'index.html',
#         site_title=site_title,
#         streams=streams,
#         highlights=highlights,
#         countries=countries,
#         selected_country=selected_country,
#         random_streams=random_streams  # 👈 pass to template
#     )


# @app.route("/page/about-us")
# def about_us():
#     return render_template("about-us.html", site_title="1X11", footer_content="© 2025 1X11")

# @app.route("/page/terms")
# def terms():
#     return render_template("terms.html", site_title="1X11", footer_content="© 2025 1X11")

# @app.route("/page/contact-us")
# def contact_us():
#     return render_template("contact-us.html", site_title="1X11", footer_content="© 2025 1X11")

# @app.route("/page/privacy")
# def privacy():
#     return render_template("privacy.html", site_title="1X11", footer_content="© 2025 1X11")

# @app.route("/page/how-to-watch")
# def how_to_watch():
#     return render_template("how-to-watch.html")
# @app.route("/racecalendar")
# def race_calendar():
#     return render_template("racecalendar.html")

# @app.route('/update_profile', methods=['POST'])
# def update_profile():
#     # Require login
#     if 'user_mobile' not in session:
#         return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

#     db = get_db()
#     current_mobile = session['user_mobile']

#     # Load current user row
#     row = db.execute("SELECT * FROM users WHERE mobile = ?", (current_mobile,)).fetchone()
#     if not row:
#         return jsonify({'status': 'error', 'message': 'User not found'}), 404

#     # Form values
#     new_name = (request.form.get('username') or '').strip()
#     old_pw   = request.form.get('old_password') or ''
#     new_pw   = request.form.get('password') or ''  # optional

#     # If username left blank, keep old one
#     if not new_name:
#         new_name = row['name']

#     # Enforce username uniqueness (other than self)
#     if new_name != row['name']:
#         taken = db.execute(
#             "SELECT 1 FROM users WHERE name = ? AND mobile <> ?",
#             (new_name, current_mobile)
#         ).fetchone()
#         if taken:
#             return jsonify({'status': 'error', 'message': 'Username already taken. Please choose another.'})

#     # If user wants to change password, verify old password hash
#     if new_pw:
#         if not check_password_hash(row['password'], old_pw):
#             return jsonify({'status': 'error', 'message': 'Old password is incorrect.'})
#         hashed_new = generate_password_hash(new_pw)
#         db.execute("UPDATE users SET name = ?, password = ? WHERE mobile = ?", (new_name, hashed_new, current_mobile))
#     else:
#         # Only update name
#         db.execute("UPDATE users SET name = ? WHERE mobile = ?", (new_name, current_mobile))

#     db.commit()

#     # Refresh session display name
#     session['user_name'] = new_name

#     return jsonify({'status': 'success', 'message': 'Profile updated successfully!'})



# # ------------------------------------------------------------------
# # ADMIN: Delete Stream
# # ------------------------------------------------------------------
# @app.route('/delete_stream/<int:stream_id>', methods=['POST'])
# def delete_stream(stream_id):
#     if not session.get('logged_in'):
#         return redirect(url_for('login'))

#     db = get_db()
#     db.execute("DELETE FROM streams WHERE id = ?", (stream_id,))
#     db.commit()
#     flash("✅ Stream deleted.")
#     return redirect('/admin')


# # ------------------------------------------------------------------
# # SIGNUP (Mobile-based, OTP)
# # ------------------------------------------------------------------
# @app.route('/signup', methods=['POST'])
# def signup():
#     db = get_db()
#     name = request.form.get('name')
#     mobile = request.form.get('mobile')
#     password = request.form.get('password')



#     # Basic mobile validation (optional: strengthen)
#     mobile_stripped = mobile.strip()
#     if len(mobile_stripped) < 5:  # naive check
#         return jsonify({'status': 'error', 'message': 'Enter a valid mobile number.'})

#     # Mobile must be unique
#     if db.execute("SELECT 1 FROM users WHERE mobile = ?", (mobile_stripped,)).fetchone():
#         return jsonify({'status': 'error', 'message': 'Mobile already registered.'})

#     # Name does not need to be unique by client requirement? (PDF said name doesn't matter)
#     # But legacy table used UNIQUE on name; so we need fallback.
#     # If name exists, auto-append digits so row inserts succeed.
#     original_name = name
#     suffix = 1
#     while db.execute("SELECT 1 FROM users WHERE name = ?", (name,)).fetchone():
#         name = f"{original_name}_{suffix}"
#         suffix += 1

#     otp = str(randint(100000, 999999))
#     otp_sessions[mobile_stripped] = otp
#     session['signup_temp'] = {'name': name, 'mobile': mobile_stripped, 'password': password}
#     print(f"[OTP DEBUG] Signup OTP for {mobile_stripped}: {otp}")

#     return jsonify({'status': 'otp_required', 'mobile': mobile_stripped, 'name': name})


# @app.route('/verify_signup_otp', methods=['POST'])
# def verify_signup_otp():
#     db = get_db()
#     mobile = request.form.get('mobile')
#     entered_otp = request.form.get('otp')
#     data = session.get('signup_temp')

#     if not data or data['mobile'] != mobile:
#         return jsonify({'status': 'error', 'message': 'Session expired or invalid.'})

#     if otp_sessions.get(mobile) == entered_otp:
#         hashed_pw = generate_password_hash(data['password'])
#         db.execute(
#             "INSERT INTO users (name, mobile, password) VALUES (?, ?, ?)",
#             (data['name'], data['mobile'], hashed_pw)
#         )
#         db.commit()

#         session.pop('signup_temp', None)
#         otp_sessions.pop(mobile, None)

#         # auto-login after signup (client PDF request)
#         session['user_mobile'] = data['mobile']
#         session['user_name'] = data['name']

#         return jsonify({'status': 'success'})
#     else:
#         return jsonify({'status': 'error', 'message': 'Invalid OTP'})


# # ------------------------------------------------------------------
# # USER LOGIN (Mobile + Password)
# # ------------------------------------------------------------------
# @app.route('/user_login', methods=['POST'])
# def user_login():
#     db = get_db()
#     # front-end label maybe "Mobile Number" - make sure HTML uses name="mobile"
#     mobile = request.form.get('username') or request.form.get('username')  # backward compatibility
#     password = request.form['password']

#     user = db.execute("SELECT * FROM users WHERE mobile = ?", (mobile,)).fetchone()

#     if user and not user['is_blocked'] and check_password_hash(user['password'], password):
#         session['user_mobile'] = user['mobile']
#         session['user_name'] = user['name']  # for header display
#         return jsonify({'status': 'success'})
#     else:
#         return jsonify({'status': 'error', 'message': '❌ Invalid mobile number or password'})


# # ------------------------------------------------------------------
# # FORGOT PASSWORD - request OTP
# # ------------------------------------------------------------------
# @app.route('/forgot_password', methods=['POST'])
# def forgot_password():
#     db = get_db()
#     user_input = request.form.get('username')

#     if not user_input:
#         return jsonify({'status': 'error', 'message': 'Username or mobile number required'})

#     # Check if input is mobile (all digits) or username
#     if user_input.isdigit():
#         user = db.execute("SELECT * FROM users WHERE mobile = ?", (user_input,)).fetchone()
#     else:
#         user = db.execute("SELECT * FROM users WHERE name = ?", (user_input,)).fetchone()

#     if not user:
#         return jsonify({'status': 'error', 'message': 'User not found'})

#     # Generate and send OTP
#     otp = generate_otp()
#     otp_sessions[user['mobile']] = otp

#     # Store which user is resetting password
#     session['reset_mobile'] = user['mobile']

#     return jsonify({'status': 'otp_sent', 'message': 'OTP sent to registered mobile number'})



# # ------------------------------------------------------------------
# # RESET PASSWORD - verify OTP + change password
# # ------------------------------------------------------------------
# @app.route('/reset_password', methods=['POST'])
# def reset_password():
#     db = get_db()
#     mobile = session.get('reset_mobile')
#     otp = request.form.get('otp')
#     new_password = request.form.get('new_password')

#     if not mobile:
#         return jsonify({'status': 'error', 'message': 'Session expired. Please start again.'})

#     if otp_sessions.get(mobile) != otp:
#         return jsonify({'status': 'error', 'message': 'Invalid OTP.'})

#     hashed_pw = generate_password_hash(new_password)
#     db.execute("UPDATE users SET password = ? WHERE mobile = ?", (hashed_pw, mobile))
#     db.commit()

#     otp_sessions.pop(mobile, None)
#     session.pop('reset_mobile', None)

#     return jsonify({'status': 'success'})


# # ------------------------------------------------------------------
# # ADMIN LOGIN
# # ------------------------------------------------------------------
# @app.route('/login', methods=['GET', 'POST'])
# def login():
#     if request.method == 'POST':
#         username = request.form.get('username')
#         password = request.form.get('password')

#         if username == 'admin' and password == 'admin123':
#             session['logged_in'] = True
#             flash("✅ Admin logged in.", "success")
#             return redirect('/admin')
#         else:
#             flash("❌ Invalid admin credentials.", "danger")
#             return redirect('/')

#     # Optional: If GET request, just go to homepage or show login form
#     return redirect('/')



# @app.route('/register', methods=['GET', 'POST'])
# def register():
#     if request.method == 'POST':
#         mobile = request.form.get('mobile')
#         password = request.form.get('password')

#         hashed_password = generate_password_hash(password)

#         conn = sqlite3.connect(DB_PATH)
#         cursor = conn.cursor()

#         # Check if mobile already exists
#         cursor.execute("SELECT * FROM users WHERE mobile = ?", (mobile,))
#         existing_user = cursor.fetchone()
#         if existing_user:
#             conn.close()
#             flash("Mobile number already registered.", "danger")
#             return redirect(url_for('register'))

#         # Register new user
#         cursor.execute("INSERT INTO users (mobile, password, is_blocked) VALUES (?, ?, ?)", (mobile, hashed_password, 0))
#         conn.commit()
#         conn.close()

#         flash("Registration successful. Please log in.", "success")
#         return redirect(url_for('login'))

#     return render_template('register.html')

# # ------------------------------------------------------------------
# # ADMIN DASHBOARD
# # ------------------------------------------------------------------
# @app.route('/admin', methods=['GET', 'POST'])
# def admin():
#     if not session.get('logged_in'):
#         return redirect('/')

#     db = get_db()

#     if request.method == 'POST':
#         if 'update_title' in request.form:
#             new_title = request.form['site_title']
#             db.execute("UPDATE settings SET value = ? WHERE key = 'site_title'", (new_title,))
#             db.commit()
#             flash("✅ Title updated successfully.")
#         elif 'title' in request.form and 'link' in request.form:
#             title = request.form['title']
#             link = request.form['link']
#             type_ = request.form['type']
#             country = request.form.get('country', 'India')  # ✅ default to 'India' or any fallback
#             visible = 1 if request.form.get('visible') else 0
#             db.execute(
#                 "INSERT INTO streams (title, link, type, visible, country) VALUES (?, ?, ?, ?, ?)",
#                 (title, link, type_, visible, country)
#             )
#             db.commit()
#             flash("✅ Stream added.")
#         return redirect('/admin')

#     streams = db.execute("SELECT * FROM streams").fetchall()
#     site_title = db.execute("SELECT value FROM settings WHERE key = 'site_title'").fetchone()['value']
#     users = db.execute("SELECT * FROM users").fetchall()

#     return render_template('admin.html', streams=streams, site_title=site_title, users=users)

# @app.route('/toggle_user_block/<int:user_id>', methods=['POST'])
# def toggle_user_block(user_id):
#     if not session.get('logged_in'):
#         return redirect('/')

#     action = request.form.get('action')
#     is_blocked = 1 if action == 'block' else 0

#     db = get_db()
#     db.execute("UPDATE users SET is_blocked = ? WHERE id = ?", (is_blocked, user_id))
#     db.commit()

#     flash("✅ User status updated.")
#     return redirect('/admin')

# # ------------------------------------------------------------------
# # LOGOUTS
# @app.route('/user_logout')
# def user_logout():
#     session.pop('user_name', None)
#     session.pop('user_mobile', None)  # <<< added
#     return redirect('/')
# @app.route('/logout')
# def logout():
#     session.clear()
#     return redirect('/')
# # APP STARTUP / DB INI
# if __name__ == '__main__':
#     if not os.path.exists(DB_PATH):
#         db_dir = os.path.dirname(DB_PATH)
#         if db_dir:
#             os.makedirs(db_dir, exist_ok=True)

#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     # Streams table
#     cursor.execute("""
#         CREATE TABLE IF NOT EXISTS streams (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             title TEXT,
#             link TEXT,
#             type TEXT,
#             visible INTEGER,
#             country TEXT
#         )
#     """)
#     # Highlights table
#     cursor.execute("""
#         CREATE TABLE IF NOT EXISTS highlights (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             title TEXT,
#             filename TEXT,
#             country TEXT
#         )
#     """)
#     # Users table (new schema)
#     cursor.execute("""
#         CREATE TABLE IF NOT EXISTS users (
#         id INTEGER PRIMARY KEY AUTOINCREMENT,
#         name TEXT,
#         mobile TEXT UNIQUE,
#         password TEXT,
#         is_blocked INTEGER DEFAULT 0
#     )

#     """)
#     # Settings table
#     cursor.execute("""
#         CREATE TABLE IF NOT EXISTS settings (
#             key TEXT PRIMARY KEY,
#             value TEXT
#         )
#     """)
#     cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('site_title', '🏇 Bangalore Race Club')")
#     conn.commit()
#     conn.close()
#     # Run migration AFTER ensuring DB file exists
#     migrate_users_add_mobile()
#     migrate_users_add_is_blocked()   # Ad
#     os.makedirs(UPLOAD_FOLDER, exist_ok=True)
#     app.run(debug=True)





























from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from random import randint
import sqlite3, os
import requests
import urllib.parse
from functools import wraps
from flask import session, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = '3f7492e598ee5dfefae0fab2bb3307c40c0627fc88bc7de9'
DB_PATH = 'database.db'
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'mp4'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Used for signup and password reset OTP flows.
otp_sessions = {}


# ------------------------------------------------------------------
# DB Helpers
# ------------------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            flash("❌ You must be logged in to access the admin panel.", "danger")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def send_sms(phone, message):
    instance_id = "cmdpprc4q43lje7u4vymr85bh"
    encoded_message = urllib.parse.quote(message)
    url = f"https://twha.inosms.com/api/sendText?token={instance_id}&phone={phone}&message={encoded_message}"
    try:
        response = requests.get(url, timeout=10)
        print(f"SMS API response code: {response.status_code}")
        print(f"SMS API response body: {response.text}")  # <--- add this line
        if response.status_code == 200:
            print(f"SMS sent successfully to {phone}")
            return True
        else:
            print(f"SMS sending failed ({response.status_code}): {response.text}")
            return False
    except Exception as e:
        print(f"Error sending SMS: {e}")
        return False

def normalize_mobile(raw_mobile):
    if not raw_mobile:
        return ""
    mobile = raw_mobile.strip().replace(" ", "").replace("-", "")
    # If number is 10 digits, add '91' prefix
    if len(mobile) == 10 and mobile.isdigit():
        mobile = "91" + mobile
    # You can add more checks if needed for +91 or starting with 0, etc.
    return mobile



def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
def migrate_users_add_is_blocked():
    if users_table_has_column('is_blocked'):
        return  # Column already exists, nothing to do

    conn = get_db()
    cur = conn.cursor()
    cur.execute("ALTER TABLE users ADD COLUMN is_blocked INTEGER DEFAULT 0")
    conn.commit()
    conn.close()
    print("[MIGRATION] Added is_blocked column to users table.")


def users_table_has_column(col_name: str) -> bool:
    """Check if 'users' table contains a given column."""
    conn = get_db()
    try:
        cur = conn.execute("PRAGMA table_info(users)")
        cols = [row['name'] for row in cur.fetchall()]
        return col_name in cols
    finally:
        conn.close()


def migrate_users_add_mobile():
    """
    If the existing users table lacks `mobile`, add it.
    If old table has `email`, we'll *attempt* to move those values into mobile
    **ONLY IF** they look numeric; otherwise leave NULL.
    """
    if users_table_has_column('mobile'):
        return  # Already migrated.

    conn = get_db()
    cur = conn.cursor()

    # Add the column (SQLite allows adding columns; UNIQUE constraint can't be added this way reliably, so skip it.)
    cur.execute("ALTER TABLE users ADD COLUMN mobile TEXT")

    # Try migrating: if old schema had an 'email' column and you actually stored mobile there,
    # copy numeric-looking email values into mobile.
    try:
        # See if 'email' column exists (legacy)
        cur.execute("PRAGMA table_info(users)")
        cols = [row['name'] for row in cur.fetchall()]
        has_email = 'email' in cols
        if has_email:
            # Copy numeric subset of email into mobile if they look like a phone number
            # e.g. stored "+911234567890" or "9876543210"
            cur.execute("SELECT id, email FROM users")
            rows = cur.fetchall()
            for rid, email_val in rows:
                if email_val and email_val.replace('+', '').replace('-', '').isdigit():
                    cur.execute("UPDATE users SET mobile = ? WHERE id = ?", (email_val, rid))
    except Exception as e:
        print("[MIGRATION WARNING] Could not migrate email->mobile:", e)

    conn.commit()
    conn.close()
    print("[MIGRATION] Added mobile column to users table.")
# ------------------------------------------------------------------
# ROUTES
# ------------------------------------------------------------------

@app.route('/')
def index():
    db = get_db()
    site_title_row = db.execute("SELECT value FROM settings WHERE key = 'site_title'").fetchone()
    site_title = site_title_row['value'] if site_title_row else '🏇 Bangalore Race Club'

    selected_country = request.args.get('country', 'All')
    user_logged_in = 'user_mobile' in session
    username = None 
    if selected_country == 'All':
        highlights = db.execute("SELECT * FROM highlights ORDER BY id DESC").fetchall()
        streams = db.execute("SELECT * FROM streams WHERE visible=1").fetchall() if user_logged_in else []
    else:
        highlights = db.execute(
            "SELECT * FROM highlights WHERE country = ? ORDER BY id DESC",
            (selected_country,)
        ).fetchall()
        streams = db.execute(
            "SELECT * FROM streams WHERE visible=1 AND country = ?",
            (selected_country,)
        ).fetchall() if user_logged_in else []

    countries = db.execute("SELECT DISTINCT country FROM streams").fetchall()

    # 🎯 Add random streams for homepage top display
    import random
    random_streams = random.sample(streams, min(2, len(streams))) if user_logged_in else []

    return render_template(
        'index.html',
        site_title=site_title,
        streams=streams,
        highlights=highlights,
        countries=countries,
        selected_country=selected_country,
        random_streams=random_streams,
        username=username
    )


@app.route("/page/about-us")
def about_us():
    return render_template("about-us.html", site_title="1X11", footer_content="© 2025 1X11")

@app.route("/page/terms")
def terms():
    return render_template("terms.html", site_title="1X11", footer_content="© 2025 1X11")

@app.route("/page/contact-us")
def contact_us():
    return render_template("contact-us.html", site_title="1X11", footer_content="© 2025 1X11")

@app.route("/page/privacy")
def privacy():
    return render_template("privacy.html", site_title="1X11", footer_content="© 2025 1X11")

@app.route("/page/how-to-watch")
def how_to_watch():
    return render_template("how-to-watch.html")

@app.route("/racecalendar")
def race_calendar():
    return render_template("racecalendar.html")
# ------------------------------------------------------------------
# SIGNUP (Mobile-based, OTP)
# ------------------------------------------------------------------
@app.route('/signup', methods=['POST'])
def signup():
    db = get_db()
    name = request.form.get('name')
    password = request.form.get('password')

    country_code = request.form.get('country_code', '91')
    mobile = request.form.get('mobile')
    full_mobile = normalize_mobile(country_code + mobile)

    if len(full_mobile) < 5:
        return jsonify({'status': 'error', 'message': 'Enter a valid mobile number.'})

    if db.execute("SELECT 1 FROM users WHERE mobile = ?", (full_mobile,)).fetchone():
        return jsonify({'status': 'error', 'message': 'Mobile already registered.'})

    original_name = name
    suffix = 1
    while db.execute("SELECT 1 FROM users WHERE name = ?", (name,)).fetchone():
        name = f"{original_name}_{suffix}"
        suffix += 1

    otp = str(randint(100000, 999999))
    otp_sessions[full_mobile] = otp
    session['signup_temp'] = {'name': name, 'mobile': full_mobile, 'password': password}

    print(f"[OTP DEBUG] Signup OTP for {full_mobile}: {otp}")
    send_sms(full_mobile, f"Your OTP is {otp}")

    return jsonify({'status': 'otp_required', 'mobile': mobile, 'name': name})


@app.route('/verify_signup_otp', methods=['POST'])
def verify_signup_otp():
    db = get_db()
    country_code = request.form.get('country_code', '91')
    mobile = request.form.get('mobile')
    full_mobile = normalize_mobile(country_code + mobile)

    entered_otp = request.form.get('otp')
    data = session.get('signup_temp')

    if not data or data['mobile'] != full_mobile:

        return jsonify({'status': 'error', 'message': 'Session expired or invalid.'})

    if otp_sessions.get(full_mobile) == entered_otp:

        hashed_pw = generate_password_hash(data['password'])
        db.execute(
            "INSERT INTO users (name, mobile, password) VALUES (?, ?, ?)",
            (data['name'], data['mobile'], hashed_pw)
        )
        db.commit()

        session.pop('signup_temp', None)
        otp_sessions.pop(mobile, None)

        # Auto-login after signup
        session['user_mobile'] = data['mobile']
        session['user_name'] = data['name']

        return jsonify({'status': 'success'})
    else:
        return jsonify({'status': 'error', 'message': 'Invalid OTP'})


# ------------------------------------------------------------------
# USER LOGIN (Mobile + Password)
# ------------------------------------------------------------------
@app.route('/user_login', methods=['POST'])
def user_login():
    db = get_db()
    mobile = request.form.get('username') or request.form.get('username')  # backward compatibility
    password = request.form['password']

    user = db.execute("SELECT * FROM users WHERE mobile = ?", (mobile,)).fetchone()

    if user and not user['is_blocked'] and check_password_hash(user['password'], password):
        session['user_mobile'] = user['mobile']
        session['user_name'] = user['name']  # for header display
        return jsonify({'status': 'success'})
    else:
        return jsonify({'status': 'error', 'message': '❌ Invalid mobile number or password'})


# ------------------------------------------------------------------
# UPDATE PROFILE
# ------------------------------------------------------------------
@app.route('/update_profile', methods=['POST'])
def update_profile():
    if 'user_mobile' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    db = get_db()
    current_mobile = session['user_mobile']
    row = db.execute("SELECT * FROM users WHERE mobile = ?", (current_mobile,)).fetchone()
    if not row:
        return jsonify({'status': 'error', 'message': 'User not found'}), 404

    new_name = (request.form.get('username') or '').strip()
    old_pw = request.form.get('old_password') or ''
    new_pw = request.form.get('password') or ''

    if not new_name:
        new_name = row['name']

    if new_name != row['name']:
        taken = db.execute(
            "SELECT 1 FROM users WHERE name = ? AND mobile <> ?",
            (new_name, current_mobile)
        ).fetchone()
        if taken:
            return jsonify({'status': 'error', 'message': 'Username already taken. Please choose another.'})

    if new_pw:
        if not check_password_hash(row['password'], old_pw):
            return jsonify({'status': 'error', 'message': 'Old password is incorrect.'})
        hashed_new = generate_password_hash(new_pw)
        db.execute("UPDATE users SET name = ?, password = ? WHERE mobile = ?", (new_name, hashed_new, current_mobile))
    else:
        db.execute("UPDATE users SET name = ? WHERE mobile = ?", (new_name, current_mobile))

    db.commit()
    session['user_name'] = new_name
    return jsonify({'status': 'success', 'message': 'Profile updated successfully!'})
# ------------------------------------------------------------------
# FORGOT PASSWORD - Request OTP
# ------------------------------------------------------------------
@app.route('/forgot_password', methods=['POST'])
def forgot_password():
    mobile = normalize_mobile(request.form.get('mobile'))

    db = get_db()
    user = db.execute("SELECT * FROM users WHERE mobile = ?", (mobile,)).fetchone()
    if not user:
        return jsonify({'status': 'error', 'message': 'Mobile number not registered.'})

    otp = str(randint(100000, 999999))
    otp_sessions[mobile] = otp
    session['reset_mobile'] = mobile
    print(f"[OTP DEBUG] Forgot Password OTP for {mobile}: {otp}")

    send_sms(mobile, f"Your OTP is {otp}")  # <-- uncommented here

    return jsonify({'status': 'otp_sent'})



# ------------------------------------------------------------------
# RESET PASSWORD - Verify OTP + Change Password
# ------------------------------------------------------------------
@app.route('/reset_password', methods=['POST'])
def reset_password():
    db = get_db()
    mobile = session.get('reset_mobile')
    otp = request.form.get('otp')
    new_password = request.form.get('new_password')

    if not mobile:
        return jsonify({'status': 'error', 'message': 'Session expired. Please start again.'})

    if otp_sessions.get(mobile) != otp:
        return jsonify({'status': 'error', 'message': 'Invalid OTP.'})

    hashed_pw = generate_password_hash(new_password)
    db.execute("UPDATE users SET password = ? WHERE mobile = ?", (hashed_pw, mobile))
    db.commit()

    otp_sessions.pop(mobile, None)
    session.pop('reset_mobile', None)

    return jsonify({'status': 'success'})


# ------------------------------------------------------------------
# ADMIN LOGIN
# ------------------------------------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if username == 'admin' and password == 'admin123':
            session['logged_in'] = True
            flash("✅ Admin logged in.", "success")
            return redirect('/admin')
        else:
            flash("❌ Invalid admin credentials.", "danger")
            return redirect('/login')

    # Render login form on GET
    return render_template('admin_login.html')  # Create this template



# ------------------------------------------------------------------
# ADMIN DASHBOARD
# ------------------------------------------------------------------
@app.route('/admin', methods=['GET', 'POST'])
@login_required
def admin():
    if not session.get('logged_in'):
        return redirect('/')

    db = get_db()

    if request.method == 'POST':
        # Update site title
        if 'update_title' in request.form:
            new_title = request.form['site_title']
            db.execute("UPDATE settings SET value = ? WHERE key = 'site_title'", (new_title,))
            db.commit()
            flash("✅ Title updated successfully.")

        # Add new stream
        elif 'title' in request.form and 'link' in request.form:
            title = request.form['title']
            link = request.form['link']
            type_ = request.form['type']
            country = request.form.get('country', 'India')  # Default country if not provided
            visible = 1 if request.form.get('visible') else 0
            db.execute(
                "INSERT INTO streams (title, link, type, visible, country) VALUES (?, ?, ?, ?, ?)",
                (title, link, type_, visible, country)
            )
            db.commit()
            flash("✅ Stream added.")
        return redirect('/admin')

    streams = db.execute("SELECT * FROM streams").fetchall()
    site_title = db.execute("SELECT value FROM settings WHERE key = 'site_title'").fetchone()['value']
    users = db.execute("SELECT * FROM users").fetchall()

    return render_template('admin.html', streams=streams, site_title=site_title, users=users)


# ------------------------------------------------------------------
# ADMIN: Delete Stream
# ------------------------------------------------------------------
@app.route('/delete_stream/<int:stream_id>', methods=['POST'])
def delete_stream(stream_id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    db = get_db()
    db.execute("DELETE FROM streams WHERE id = ?", (stream_id,))
    db.commit()
    flash("✅ Stream deleted.")
    return redirect('/admin')


# ------------------------------------------------------------------
# ADMIN: Toggle User Block Status
# ------------------------------------------------------------------
@app.route('/toggle_user_block/<int:user_id>', methods=['POST'])
def toggle_user_block(user_id):
    if not session.get('logged_in'):
        return redirect('/')

    action = request.form.get('action')
    is_blocked = 1 if action == 'block' else 0

    db = get_db()
    db.execute("UPDATE users SET is_blocked = ? WHERE id = ?", (is_blocked, user_id))
    db.commit()

    flash("✅ User status updated.")
    return redirect('/admin')
# ------------------------------------------------------------------
# LOGOUT ROUTES
# ------------------------------------------------------------------
@app.route('/user_logout')
def user_logout():
    session.pop('user_name', None)
    session.pop('user_mobile', None)
    return redirect('/')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# ------------------------------------------------------------------
# APP STARTUP AND DATABASE INITIALIZATION
# ------------------------------------------------------------------
if __name__ == '__main__':
    if not os.path.exists(DB_PATH):
        db_dir = os.path.dirname(DB_PATH)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Streams table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS streams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            link TEXT,
            type TEXT,
            visible INTEGER,
            country TEXT
        )
    """)
    
    # Highlights table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS highlights (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            filename TEXT,
            country TEXT
        )
    """)
    
    # Users table (new schema)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            mobile TEXT UNIQUE,
            password TEXT,
            is_blocked INTEGER DEFAULT 0
        )
    """)
    
    # Settings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    
    # Default site title
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('site_title', '🏇 Bangalore Race Club')")
    conn.commit()
    conn.close()
    
    # Run migrations
    migrate_users_add_mobile()
    migrate_users_add_is_blocked()
    
    # Ensure upload folder exists
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    # Start Flask app
    app.run(debug=True)
