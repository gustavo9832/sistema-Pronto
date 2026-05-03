import sqlite3

def conectar():
    return sqlite3.connect("catequese.db")

def criar_tabelas():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuario (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT UNIQUE,
        senha TEXT,
        tipo TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS turma (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        catequista_id INTEGER
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS crianca (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        turma_id INTEGER
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS presenca (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        crianca_id INTEGER,
        data TEXT,
        status TEXT,
        justificativa TEXT
    )
    """)

    conn.commit()
    conn.close()