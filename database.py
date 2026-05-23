import oracledb
from config import Config

def get_db_connection():
    try:
        conn = oracledb.connect(
            user=Config.ORACLE_USER,
            password=Config.ORACLE_PASSWORD,
            dsn=Config.ORACLE_DSN
        )
        return conn
    except Exception as e:
        print(f"CRITICAL DATABASE ERROR: {str(e)}")
        return None

def init_db():
    conn = get_db_connection()
    if conn:
        try:
            with open('schema.sql', 'r') as f:
                sql_script = f.read()
            
            cursor = conn.cursor()
            # Split by semicolon and execute each statement
            # Oracle doesn't support executing multiple statements at once easily via this method,
            # so we'll split and execute carefully.
            for statement in sql_script.split(';'):
                if statement.strip():
                    cursor.execute(statement)
            conn.commit()
            print("Database initialized successfully.")
        except Exception as e:
            print(f"Error initializing database: {e}")
        finally:
            conn.close()
