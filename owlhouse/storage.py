import os, sqlite3, json
from pathlib import Path
from datetime import datetime

APP_DIR = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "OwlhouseStudio"
PROFILE_DIR = APP_DIR / "browser_profiles"
DB_PATH = APP_DIR / "owlhouse.db"

def ensure_dirs():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)

def connect():
    ensure_dirs()
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS accounts(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL, provider TEXT NOT NULL, mode TEXT NOT NULL,
          model TEXT DEFAULT '', base_url TEXT DEFAULT '', web_url TEXT DEFAULT '',
          secret_ref TEXT DEFAULT '', enabled INTEGER DEFAULT 1,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages(
          id INTEGER PRIMARY KEY AUTOINCREMENT, account_id INTEGER,
          role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL,
          FOREIGN KEY(account_id) REFERENCES accounts(id) ON DELETE SET NULL
        );
        CREATE TABLE IF NOT EXISTS tasks(
          id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
          details TEXT DEFAULT '', status TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS workflows(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          definition TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        """)
    seed_tasks()

def now():
    return datetime.now().isoformat(timespec="seconds")

def list_accounts():
    with connect() as c:
        return [dict(x) for x in c.execute("SELECT * FROM accounts ORDER BY id DESC")]

def save_account(data, account_id=None):
    with connect() as c:
        if account_id:
            c.execute("""UPDATE accounts SET name=?,provider=?,mode=?,model=?,base_url=?,web_url=?,enabled=?
                         WHERE id=?""",
                      (data["name"],data["provider"],data["mode"],data.get("model",""),
                       data.get("base_url",""),data.get("web_url",""),data.get("enabled",1),account_id))
            return account_id
        cur=c.execute("""INSERT INTO accounts(name,provider,mode,model,base_url,web_url,secret_ref,enabled,created_at)
                         VALUES(?,?,?,?,?,?,?,1,?)""",
                      (data["name"],data["provider"],data["mode"],data.get("model",""),
                       data.get("base_url",""),data.get("web_url",""),data.get("secret_ref",""),now()))
        return cur.lastrowid

def delete_account(account_id):
    with connect() as c:
        c.execute("DELETE FROM accounts WHERE id=?",(account_id,))

def add_message(account_id, role, content):
    with connect() as c:
        c.execute("INSERT INTO messages(account_id,role,content,created_at) VALUES(?,?,?,?)",
                  (account_id,role,content,now()))

def recent_messages(limit=100):
    with connect() as c:
        return [dict(x) for x in c.execute(
            "SELECT m.*,a.name account_name FROM messages m LEFT JOIN accounts a ON a.id=m.account_id ORDER BY m.id DESC LIMIT ?",
            (limit,))][::-1]

STATUSES=["Mới","Sẵn sàng","Đang làm","Chờ duyệt","Hoàn thành","Lỗi"]

def seed_tasks():
    with connect() as c:
        n=c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        if not n:
            c.execute("INSERT INTO tasks(title,details,status,updated_at) VALUES(?,?,?,?)",
                      ("Chào mừng đến Owlhouse Studio","Tạo thẻ công việc đầu tiên của bạn.","Mới",now()))

def list_tasks():
    with connect() as c:
        return [dict(x) for x in c.execute("SELECT * FROM tasks ORDER BY id DESC")]

def add_task(title, details, status="Mới"):
    with connect() as c:
        c.execute("INSERT INTO tasks(title,details,status,updated_at) VALUES(?,?,?,?)",
                  (title,details,status,now()))

def update_task(task_id,status):
    with connect() as c:
        c.execute("UPDATE tasks SET status=?,updated_at=? WHERE id=?",(status,now(),task_id))

def delete_task(task_id):
    with connect() as c:
        c.execute("DELETE FROM tasks WHERE id=?",(task_id,))

def save_workflow(name, steps):
    with connect() as c:
        c.execute("INSERT INTO workflows(name,definition,updated_at) VALUES(?,?,?)",
                  (name,json.dumps(steps,ensure_ascii=False),now()))

def list_workflows():
    with connect() as c:
        return [dict(x) for x in c.execute("SELECT * FROM workflows ORDER BY id DESC")]
