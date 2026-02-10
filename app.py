from flask import Flask, render_template, request, redirect, url_for, flash, session, g
import mysql.connector
import os
from dotenv import load_dotenv
import certifi
import threading
import sys
import webbrowser
import platform
import subprocess

load_dotenv()

app = Flask(__name__)
app.secret_key = 'super_secret_key'  # Needed for flash messages

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = mysql.connector.connect(
            host=os.getenv('TIDB_HOST'),
            port=int(os.getenv('TIDB_PORT', 4000)),
            user=os.getenv('TIDB_USER'),
            password=os.getenv('TIDB_PASSWORD'),
            database=os.getenv('TIDB_DATABASE'),
            ssl_ca=certifi.where(),
            charset='utf8mb4',
            collation='utf8mb4_general_ci'
        )
    return db

def get_db_cursor():
    db = get_db()
    return db.cursor(dictionary=True)

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    try:
        conn = mysql.connector.connect(
            host=os.getenv('TIDB_HOST'),
            port=int(os.getenv('TIDB_PORT', 4000)),
            user=os.getenv('TIDB_USER'),
            password=os.getenv('TIDB_PASSWORD'),
            database=os.getenv('TIDB_DATABASE'),
            ssl_ca=certifi.where()
        )
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS bookings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                service_name VARCHAR(255) NOT NULL,
                name VARCHAR(255) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                booking_date DATE NOT NULL,
                booking_time TIME NOT NULL,
                student_id VARCHAR(50)
            )
        ''')
        conn.commit()
        c.close()
        conn.close()
    except Exception as e:
        print(f"Error initializing database: {e}")

# initialize database only if not running on Vercel build environment or if credentials exist
if os.getenv('TIDB_HOST'):
    init_db()



# Mock database for services (Sports Courts)
SERVICES = [
    {
        'id': 1, 
        'name': 'สนามฟุตซอล', 
        'desc': 'สนามมาตรฐาน สำหรับแข่ง 5 คน พื้นยางคุณภาพสูง',
        'image': 'https://img2.pic.in.th/8bbc90_39ae80b171d04e31aca3d644a910177cmv2.gif',
        'amenities': ['ไฟสปอร์ตไลท์', 'ที่จอดรถ', 'ห้องน้ำ']
    },
    {
        'id': 2, 
        'name': 'สนามฟุตบอล', 
        'desc': 'สนามพรีเมียม หญ้าเทียมเกรดเอ สำหรับทีมใหญ่',
        'image': 'https://img5.pic.in.th/file/secure-sv1/d41f49001a22255fb8166ef836736c4a.gif',
        'amenities': ['หญ้าเทียมพรีเมียม', 'น้ำดื่มฟรี', 'ที่นั่งผู้ชม']
    },
    {
        'id': 3, 
        'name': 'สนามบอลเล', 
        'desc': 'สนามวอลเลย์บอล พร้อมตาข่ายและระบบแสงไฟมาตรฐาน',
        'image': 'https://img2.pic.in.th/200waa4efa0b4b9958ad.gif',
        'amenities': ['ลูกบอลให้ยืม', 'นกหวีด', 'ระบบไฟสว่างพิเศษ']
    },
    {
        'id': 4, 
        'name': 'สนามตะกร้อ', 
        'desc': 'สนามเซปักตะกร้อ พื้นที่ได้มาตรฐาน พร้อมแข่ง',
        'image': 'https://img2.pic.in.th/114615199.gif',
        'amenities': ['ลูกตะกร้อฟรี', 'พื้นที่พักผ่อน', 'พัดลมไอน้ำ']
    },
    {
        'id': 5, 
        'name': 'สนามแบต', 
        'desc': 'สนามแบดมินตัน ในร่ม พื้นยางกันลื่น ลดแรงกระแทก',
        'image': 'https://img2.pic.in.th/9aa35762cee0b5bf787568bbbb65f672.gif',
        'amenities': ['ไม้แบตให้เช่า', 'ห้องแอร์', 'ห้องอาบน้ำ']
    },
    {
        'id': 6, 
        'name': 'สนามบาส', 
        'desc': 'สนามบาสเกตบอล แป้นโปร่งใสมาตรฐาน พื้นปาร์เก้เงางาม',
        'image': 'https://img2.pic.in.th/edfee05b89b27d793fe6fc9918614093.gif',
        'amenities': ['แป้นปรับระดับ', 'ตู้กดน้ำ', 'WiFi ฟรี']
    },
]



@app.route('/')
def home():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')

@app.route('/services')
def services():
    if 'user' not in session:
        return redirect(url_for('login', next=url_for('services')))
    return render_template('services.html', services=SERVICES)

@app.route('/booking', methods=['GET', 'POST'])
def booking():
    if 'user' not in session:
        flash('กรุณาเข้าสู่ระบบก่อนจองสนาม', 'warning')
        return redirect(url_for('login', next=url_for('booking')))
    if request.method == 'POST':
        service_name = request.form.get('service')
        name = request.form.get('name')
        phone = request.form.get('phone')
        date = request.form.get('date')
        time = request.form.get('time')
        
        # Save to DB
        db = get_db()
        cursor = db.cursor()
        cursor.execute('INSERT INTO bookings (service_name, name, phone, booking_date, booking_time, student_id) VALUES (%s, %s, %s, %s, %s, %s)',
                    (service_name, name, phone, date, time, session.get('user', 'Guest')))
        db.commit()
        cursor.close()
        
        flash('จองสนามเรียบร้อยแล้ว!', 'success')
        return redirect(url_for('my_bookings'))
    
    selected_service_name = request.args.get('service')
    current_service = next((s for s in SERVICES if s['name'] == selected_service_name), None)
    return render_template('booking.html', services=SERVICES, selected=selected_service_name, current_service=current_service)

@app.route('/confirmation')
def confirmation():
    return render_template('confirmation.html')



@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        if student_id and len(student_id) == 13 and student_id.isdigit():
            session['user'] = student_id
            flash(f'ยินดีต้อนรับ! รหัสนักศึกษา {student_id}', 'success')
            next_page = request.form.get('next')
            if not next_page or next_page == 'None':
                return redirect(url_for('home'))
            return redirect(next_page)
        else:
            flash('กรุณากรอกรหัสนักศึกษาให้ถูกต้อง (13 หลัก)', 'danger')
    
    return render_template('login.html', next=request.args.get('next', ''))

@app.route('/logout')
def logout():
    session.pop('user', None)
    flash('ออกจากระบบเรียบร้อยแล้ว', 'success')
    return redirect(url_for('home'))

@app.route('/status')
def status():
    if 'user' not in session:
        return redirect(url_for('login', next=url_for('status')))
    
    cursor = get_db_cursor()
    cursor.execute('SELECT service_name as service, name, phone, booking_date as date, booking_time as time, student_id FROM bookings')
    bookings = cursor.fetchall()
    cursor.close()
    return render_template('status.html', bookings=bookings, services=SERVICES)

@app.route('/my-bookings')
def my_bookings():
    if 'user' not in session:
        return redirect(url_for('login', next=url_for('my_bookings')))
    
    cursor = get_db_cursor()
    cursor.execute('SELECT id, service_name as service, name, phone, booking_date as date, booking_time as time, student_id FROM bookings WHERE student_id = %s ORDER BY id DESC', (session['user'],))
    bookings = cursor.fetchall()
    cursor.close()
    return render_template('my_bookings.html', bookings=bookings)

@app.route('/cancel-booking/<int:booking_id>', methods=['POST'])
def cancel_booking(booking_id):
    if 'user' not in session:
        return redirect(url_for('login'))
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    # Ensure user only deletes their OWN booking
    cursor.execute('SELECT * FROM bookings WHERE id = %s AND student_id = %s', (booking_id, session['user']))
    booking = cursor.fetchone()
    if booking:
        cursor.execute('DELETE FROM bookings WHERE id = %s', (booking_id,))
        db.commit()
        flash('ยกเลิกการจองเรียบร้อยแล้ว', 'success')
    else:
        flash('ไม่พบข้อมูลการจองหรือคุณไม่มีสิทธิ์ยกเลิกรายการนี้', 'danger')
    cursor.close()
        
    return redirect(url_for('my_bookings'))

# --- Admin Routes ---

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        password = request.form.get('password')
        if password == 'admin1234':  # Hardcoded password for simplicity
            session['is_admin'] = True
            flash('เข้าสู่ระบบผู้ดูแลระบบเรียบร้อยแล้ว', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('รหัสผ่านไม่ถูกต้อง', 'danger')
    
    return render_template('admin_login.html')

@app.route('/admin')
@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('is_admin'):
        flash('กรุณาเข้าสู่ระบบก่อนเข้าถึงหน้านี้', 'warning')
        return redirect(url_for('admin_login'))
    
    cursor = get_db_cursor()
    cursor.execute('SELECT * FROM bookings ORDER BY id DESC')
    bookings = cursor.fetchall()
    cursor.close()
    return render_template('admin_dashboard.html', bookings=bookings)

@app.route('/admin/logout')
def admin_logout():
    session.pop('is_admin', None)
    flash('ออกจากระบบผู้ดูแลระบบแล้ว', 'info')
    return redirect(url_for('home'))

@app.route('/admin/delete/<int:booking_id>', methods=['POST'])
def delete_booking(booking_id):
    if not session.get('is_admin'):
        return redirect(url_for('admin_login'))
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute('DELETE FROM bookings WHERE id = %s', (booking_id,))
    db.commit()
    cursor.close()
    flash('ลบข้อมูลการจองเรียบร้อยแล้ว', 'success')
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    def open_browser():
        # URL of the Flask app
        url = 'http://127.0.0.1:5000'
        
        # Try to open in "app mode" (without address bar) using Edge or Chrome
        if platform.system() == 'Windows':
            try:
                # Try Edge first (common on Windows)
                subprocess.Popen(['start', 'msedge', f'--app={url}'], shell=True)
            except Exception:
                try:
                    # Try Chrome
                    subprocess.Popen(['start', 'chrome', f'--app={url}'], shell=True)
                except Exception:
                    # Fallback to default browser
                    webbrowser.open(url)
        else:
            # Non-Windows, just open default browser
            webbrowser.open(url)

    # Start Flask server
    # Note: We don't use threading here for opening browser because we want to ensure server is ready or start it quickly.
    # But usually app.run blocks, so we open browser in a separate timer/thread.
    threading.Timer(1.5, open_browser).start()
    
    # Run the Flask app
    app.run(host='127.0.0.1', port=5000, debug=False)
