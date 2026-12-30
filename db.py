import os,pymysql
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

load_dotenv()

def connect():
    conn = pymysql.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        charset="utf8mb4",
        cursorclass = DictCursor
    )
    cursor = conn.cursor()
    return conn, cursor


def insert_message(role,content):
    conn, cursor = connect()
    sql = """
        INSERT INTO chat_messages (role, content)
        VALUES (%s, %s)
    """
    res = cursor.execute(sql,(role,content))
    conn.commit()

    cursor.close()
    conn.close()
    return res

def get_messages(num):
    conn,cursor = connect()
    sql = f"""
        select session_id,role,content,created_at
        from chat_messages order by created_at desc limit {num}
    """
    cursor.execute(sql)
    res = cursor.fetchall()
    return res


