import os
from dotenv import load_dotenv

# Load variables from .env
basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))

class Config:
    # Flask Protection
    SECRET_KEY = os.environ.get('SECRET_KEY', 'vela_luxury_secret_99')
    
    # Oracle Connection Parameters (Read from .env)
    ORACLE_USER = os.environ.get('ORACLE_USER', 'SYSTEM')
    ORACLE_PASSWORD = os.environ.get('ORACLE_PASSWORD')
    ORACLE_DSN = os.environ.get('ORACLE_DSN', 'localhost:1521/XEPDB1')
    
    # Session Management (Simplified to fix cookie error)
    SESSION_TYPE = 'filesystem'
    SESSION_PERMANENT = False
    SESSION_USE_SIGNER = False  # Set to False to prevent the bytes/string error
