from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_bcrypt import Bcrypt
from flask_session import Session
from config import Config
from database import get_db_connection
import random
import string

app = Flask(__name__)
app.config.from_object(Config)

bcrypt = Bcrypt(app)
Session(app)

# Helper function to generate account number
def generate_account_number():
    return 'VELA' + ''.join(random.choices(string.digits, k=10))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
        
        conn = get_db_connection()
        if conn:
            try:
                cursor = conn.cursor()
                # Check if user already exists
                cursor.execute("SELECT user_id FROM users WHERE email = :1", (email,))
                if cursor.fetchone():
                    flash('Email already exists.', 'error')
                    return redirect(url_for('signup'))

                # Insert user
                user_id_var = cursor.var(int)
                cursor.execute(
                    "INSERT INTO users (first_name, last_name, email, password_hash) VALUES (:1, :2, :3, :4) RETURNING user_id INTO :5",
                    (first_name, last_name, email, hashed_pw, user_id_var)
                )
                user_id = user_id_var.getvalue()[0]
                
                # Create default account
                acc_num = generate_account_number()
                cursor.execute(
                    "INSERT INTO accounts (user_id, account_number, balance) VALUES (:1, :2, :3)",
                    (user_id, acc_num, 5000.00) 
                )
                
                # Add welcome analytics
                cursor.execute(
                    "INSERT INTO vela_analytics (user_id, metric_type, metric_value, category) VALUES (:1, 'CREDIT_SCORE', 750, 'INITIAL')",
                    (user_id,)
                )
                
                conn.commit()
                flash('Welcome to VELA.', 'success')
                return redirect(url_for('login'))
            except Exception as e:
                conn.rollback()
                print(f"Signup error: {e}")
                flash(f'Luxury access denied: {str(e)}', 'error')
            finally:
                conn.close()
        else:
            flash("System Offline: Database connection failed.", "error")
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        conn = get_db_connection()
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT user_id, password_hash, first_name FROM users WHERE email = :1", (email,))
                user = cursor.fetchone()
                
                if user and bcrypt.check_password_hash(user[1], password):
                    session['user_id'] = user[0]
                    session['first_name'] = user[2]
                    flash('Login successful.', 'success')
                    return redirect(url_for('dashboard'))
                else:
                    flash('Invalid credentials.', 'error')
            except Exception as e:
                print(f"Login error: {e}")
                flash(f'Credentials rejected: {str(e)}', 'error')
            finally:
                conn.close()
        else:
            flash("System Offline: Connection to VELA Vault failed.", "error")
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db_connection()
    data = {}
    if conn:
        try:
            cursor = conn.cursor()
            # Get account details
            cursor.execute("SELECT account_id, account_number, balance FROM accounts WHERE user_id = :1", (user_id,))
            data['account'] = cursor.fetchone()
            
            # Get recent transactions
            if data['account']:
                cursor.execute("""
                    SELECT transaction_type, amount, description, created_at 
                    FROM transactions 
                    WHERE account_id = :1 
                    ORDER BY created_at DESC 
                    FETCH FIRST 5 ROWS ONLY
                """, (data['account'][0],))
                data['transactions'] = cursor.fetchall()
            
            # Get VELA analytics
            cursor.execute("SELECT metric_type, metric_value FROM vela_analytics WHERE user_id = :1", (user_id,))
            data['analytics'] = {row[0]: row[1] for row in cursor.fetchall()}

            # Get Savings Goals
            cursor.execute("SELECT goal_name, target_amount, current_amount FROM savings_goals WHERE user_id = :1", (user_id,))
            data['savings'] = cursor.fetchall()
            
        finally:
            conn.close()
    
    return render_template('dashboard.html', data=data)

@app.route('/get_recipient_name/<account_number>')
def get_recipient_name(account_number):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT u.first_name, u.last_name 
        FROM users u 
        JOIN accounts a ON u.user_id = a.user_id 
        WHERE a.account_number = :1
    """, (account_number,))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return jsonify({'success': True, 'name': f"{user[0]} {user[1]}"})
    return jsonify({'success': False, 'message': 'Account not found'})

@app.route('/transfer', methods=['GET', 'POST'])
def transfer():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get user's account info
    cursor.execute("SELECT * FROM accounts WHERE user_id = :1", (user_id,))
    user_account = cursor.fetchone()
    
    if not user_account:
        flash("Account not found.", "error")
        return redirect(url_for('dashboard'))

    account_dict = {
        'account_id': user_account[0],
        'user_id': user_account[1],
        'account_number': user_account[2],
        'balance': float(user_account[3]),
        'account_type': user_account[4]
    }

    if request.method == 'POST':
        recipient_number = (request.form.get('recipient') or "").strip()
        amount_str = request.form.get('amount')
        description = request.form.get('purpose') or 'Relocation of capital'
        input_pin = request.form.get('pin')

        try:
            amount = float(amount_str)
            if amount <= 0:
                flash("Invalid amount.", "error")
                return redirect(url_for('transfer'))

            # 1. Verify PIN
            cursor.execute("SELECT transaction_pin FROM users WHERE user_id = :1", (user_id,))
            user_pin = cursor.fetchone()[0]
            if input_pin != user_pin:
                flash("Invalid Transaction PIN. Access Denied.", "error")
                return redirect(url_for('transfer'))

            # 2. Check recipient
            cursor.execute("SELECT account_id, balance FROM accounts WHERE account_number = :1", (recipient_number,))
            recipient = cursor.fetchone()
            
            if not recipient:
                flash("Recipient account not found.", "error")
            elif recipient[0] == account_dict['account_id']:
                flash("You cannot transfer to yourself.", "error")
            elif amount > account_dict['balance']:
                flash("Insufficient liquidity.", "error")
            else:
                # Execute Transfer
                cursor.execute("UPDATE accounts SET balance = balance - :1 WHERE account_id = :2", (amount, account_dict['account_id']))
                cursor.execute("UPDATE accounts SET balance = balance + :1 WHERE account_id = :2", (amount, recipient[0]))
                
                # Record Transactions
                tx_id_var = cursor.var(int)
                cursor.execute(
                    """INSERT INTO transactions (account_id, transaction_type, amount, description, reference_account_id) 
                       VALUES (:1, 'TRANSFER_OUT', :2, :3, :4) RETURNING transaction_id INTO :5""",
                    (account_dict['account_id'], amount, f"To {recipient_number}: {description}", recipient[0], tx_id_var)
                )
                tx_id = tx_id_var.getvalue()[0]

                cursor.execute(
                    """INSERT INTO transactions (account_id, transaction_type, amount, description, reference_account_id) 
                       VALUES (:1, 'TRANSFER_IN', :2, :3, :4)""",
                    (recipient[0], amount, f"From {account_dict['account_number']}: {description}", account_dict['account_id'])
                )
                
                conn.commit()
                return redirect(url_for('receipt', tx_id=tx_id))

        except Exception as e:
            conn.rollback()
            flash(f"Transfer Error: {str(e)}", "error")
        finally:
            conn.close()

    return render_template('transfer.html', account=account_dict)

@app.route('/receipt/<int:tx_id>')
def receipt(tx_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT t.transaction_id, t.amount, t.description, t.created_at, a.account_number 
        FROM transactions t 
        JOIN accounts a ON t.reference_account_id = a.account_id 
        WHERE t.transaction_id = :1
    """, (tx_id,))
    data = cursor.fetchone()
    conn.close()
    
    if not data:
        return redirect(url_for('dashboard'))
        
    tx_data = {
        'id': data[0],
        'amount': data[1],
        'description': data[2],
        'date': data[3],
        'recipient': data[4]
    }
    return render_template('receipt.html', tx=tx_data)

@app.route('/savings', methods=['GET', 'POST'])
def savings():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        goal_name = request.form.get('goal_name')
        target_amount = request.form.get('target_amount')
        deadline = request.form.get('deadline')

        try:
            cursor.execute(
                "INSERT INTO savings_goals (user_id, goal_name, target_amount, deadline) VALUES (:1, :2, :3, TO_DATE(:4, 'YYYY-MM-DD'))",
                (user_id, goal_name, target_amount, deadline)
            )
            conn.commit()
            flash(f"'{goal_name}' ritual has been initiated.", "success")
        except Exception as e:
            conn.rollback()
            flash(f"Error initiating ritual: {str(e)}", "error")

    # Fetch existing goals
    cursor.execute("SELECT goal_id, goal_name, target_amount, current_amount, deadline FROM savings_goals WHERE user_id = :1", (user_id,))
    goals = cursor.fetchall()
    
    # Get balance for contribution context
    cursor.execute("SELECT balance FROM accounts WHERE user_id = :1", (user_id,))
    balance = cursor.fetchone()[0]
    
    conn.close()
    return render_template('savings.html', goals=goals, balance=balance)

@app.route('/security', methods=['GET', 'POST'])
def security():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'update_password':
            new_password = request.form.get('new_password')
            cursor.execute("UPDATE users SET password = :1 WHERE user_id = :2", (new_password, user_id))
            conn.commit()
            flash("Login credentials successfully rotated.", "success")
            
        elif action == 'update_pin':
            new_pin = request.form.get('new_pin')
            if len(new_pin) == 4 and new_pin.isdigit():
                cursor.execute("UPDATE users SET transaction_pin = :1 WHERE user_id = :2", (new_pin, user_id))
                conn.commit()
                flash("Vault PIN updated successfully.", "success")
            else:
                flash("PIN must be exactly 4 digits.", "error")

    conn.close()
    return render_template('security.html')

@app.route('/insights')
def insights():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('insights.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
def admin_dashboard():
    conn = get_db_connection()
    data = {}
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT count(*) FROM users")
            data['user_count'] = cursor.fetchone()[0]
            cursor.execute("SELECT count(*) FROM transactions")
            data['transaction_count'] = cursor.fetchone()[0]
        finally:
            conn.close()
    return render_template('admin/dashboard.html', data=data)

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True, port=5050)
