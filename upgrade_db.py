import oracledb
import os
from dotenv import load_dotenv

def upgrade_db():
    load_dotenv()
    try:
        conn = oracledb.connect(
            user=os.getenv('ORACLE_USER'), 
            password=os.getenv('ORACLE_PASSWORD'), 
            dsn=os.getenv('ORACLE_DSN')
        )
        cursor = conn.cursor()
        
        print("Upgrading database: Adding transaction_pin column...")
        cursor.execute("ALTER TABLE users ADD transaction_pin VARCHAR2(4) DEFAULT '1234'")
        conn.commit()
        print("Successfully added transaction_pin column.")
        
    except oracledb.DatabaseError as e:
        error_obj, = e.args
        if error_obj.code == 904: # Column already exists
            print("Note: transaction_pin column already exists.")
        else:
            print(f"Database Error: {e}")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    upgrade_db()
