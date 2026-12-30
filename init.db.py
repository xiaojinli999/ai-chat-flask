import os,pymysql
from dotenv import load_dotenv
from db import connect

load_dotenv()


def init_database():
    conn = pymysql.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        charset="utf8mb4"
        )
    cursor = conn.cursor()
    sql = f"create database if not exists {os.getenv('DB_NAME')}"

    cursor.execute(sql)

    cursor.close()
    conn.close()


def init_table():
    conn = pymysql.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        charset="utf8mb4"
    )
    cursor = conn.cursor()
    sql = f"use `{os.getenv('DB_NAME')}`"
    create_table_sql = """
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INT AUTO_INCREMENT PRIMARY KEY,
                session_id VARCHAR(64) NOT NULL DEFAULT 'default',
                role VARCHAR(20) NOT NULL,
                content TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
    cursor.execute(sql)
    cursor.execute(create_table_sql)
    conn.commit()
    cursor.close()
    conn.close()


# def insert_message(role,content):
#     conn, cursor = connect()
#     sql = """
#         INSERT INTO chat_messages (role, content)
#         VALUES (%s, %s)
#     """
#     res = cursor.execute(sql)
#     conn.commit()
#
#     cursor.close()
#     conn.close()
#     return res






if __name__ == "__main__":
    init_database()
    init_table()









