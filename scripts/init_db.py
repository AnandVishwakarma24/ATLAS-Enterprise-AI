from pathlib import Path
import os

import psycopg
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
SCHEMA = ROOT / 'infra' / 'schema.sql'
REQUIRED = ('documents', 'feedback', 'audit_events', 'approvals', 'chat_messages')

def main():
    url = os.getenv('DATABASE_URL', '').strip()
    if not url:
        print("ERROR: set a real DATABASE_URL in .evn file")
        return 1
    if not SCHEMA.is_file():
        print(f"ERROR: Schema not found at {SCHEMA}")
        return 1
    print('Connecting to PostgreSQL (credentials hidden)...')
    try:
        with psycopg.connect(url, connect_timeout=15) as conn:
            with conn.transaction():
                conn.execute(SCHEMA.read_text(encoding='utf-8'))
            with conn.cursor() as cur:
                cur.execute('SELECT current_database()')
                db_name = cur.fetchone()[0]
                cur.execute('SELECT to_regclass(%s)', ('public.chat_messages',))
                if cur.fetchone()[0] is None:
                    raise RuntimeError('chat_messages table not found in schema')
                for table in REQUIRED:
                    cur.execute('SELECT to_regclass(%s)', (f'public.{table}',))
                    if cur.fetchone()[0] is None:
                        raise RuntimeError(f'{table} table not found in schema')
            print(f"Database {db_name} initialized successfully; verified {len(REQUIRED)} tables.")
            print("You can now run the app with `python -m app`")
            return 0
    except Exception as e:
        print(f"ERROR: Database initialization failed: {type(e).__name__}: {e}")
        return 1


if __name__ == '__main__':
    raise SystemExit(main())