from flask import Flask, render_template, request, redirect, session, flash
from database import conectar, criar_tabelas

app = Flask(__name__)
app.secret_key = "123456"

criar_tabelas()

# 🔐 CRIAR ADMIN AUTOMÁTICO
def criar_admin():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT,
            email TEXT,
            senha TEXT,
            tipo TEXT
        )
    """)

    cursor.execute("SELECT * FROM usuario WHERE email='admin@gmail.com'")
    if not cursor.fetchone():
        cursor.execute("""
            INSERT INTO usuario (nome,email,senha,tipo)
            VALUES ('Admin','admin@gmail.com','123','admin')
        """)
        conn.commit()

    conn.close()

criar_admin()

# 🏠 HOME
@app.route('/')
def home():
    if "usuario_id" not in session:
        return redirect('/login')

    if session["tipo"] == "admin":
        return redirect('/admin')

    return redirect('/catequista')


# 🔑 LOGIN
@app.route('/login')
def login():
    return render_template('login.html')


@app.route('/autenticar', methods=['POST'])
def autenticar():
    email = request.form.get('email').strip()
    senha = request.form.get('senha').strip()

    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, nome, tipo
        FROM usuario
        WHERE email=? AND senha=?
    """, (email, senha))

    usuario = cursor.fetchone()
    conn.close()

    if usuario:
        session['usuario_id'] = usuario[0]
        session['usuario_nome'] = usuario[1]
        session['tipo'] = usuario[2]

        if usuario[2] == "admin":
            return redirect('/admin')
        else:
            return redirect('/catequista')

    flash("Login inválido")
    return redirect('/login')


# 🚪 LOGOUT
@app.route('/deslogar')
def deslogar():
    session.clear()
    return redirect('/login')


# 👑 ADMIN
@app.route('/admin')
def admin():
    if session.get("tipo") != "admin":
        return redirect('/login')

    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT id,nome FROM usuario WHERE tipo='catequista'")
    catequistas = cursor.fetchall()

    cursor.execute("SELECT id,nome FROM turma")
    turmas = cursor.fetchall()

    cursor.execute("SELECT id,nome,turma_id FROM crianca")
    criancas = cursor.fetchall()

    conn.close()

    return render_template('admin.html',
                           catequistas=catequistas,
                           turmas=turmas,
                           criancas=criancas)


# ➕ CADASTROS
@app.route('/cadastrar_catequista', methods=['POST'])
def cadastrar_catequista():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO usuario (nome,email,senha,tipo)
        VALUES (?,?,?,'catequista')
    """, (
        request.form['nome'],
        request.form['email'],
        request.form['senha']
    ))

    conn.commit()
    conn.close()
    return redirect('/admin')


@app.route('/cadastrar_turma', methods=['POST'])
def cadastrar_turma():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO turma (nome,catequista_id)
        VALUES (?,?)
    """, (
        request.form['nome'],
        request.form['catequista_id']
    ))

    conn.commit()
    conn.close()
    return redirect('/admin')


@app.route('/cadastrar_crianca', methods=['POST'])
def cadastrar_crianca():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO crianca (nome,turma_id)
        VALUES (?,?)
    """, (
        request.form['nome'],
        request.form['turma_id']
    ))

    conn.commit()
    conn.close()
    return redirect('/admin')


# 👩‍🏫 CATEQUISTA
@app.route('/catequista')
def catequista():
    usuario_id = session['usuario_id']

    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM turma WHERE catequista_id=?", (usuario_id,))
    turma = cursor.fetchone()

    cursor.execute("SELECT id,nome FROM crianca WHERE turma_id=?", (turma[0],))
    criancas = cursor.fetchall()

    conn.close()

    return render_template('catequista.html', criancas=criancas)


# 📌 PRESENÇA
@app.route('/registrar_presenca', methods=['POST'])
def registrar_presenca():
    data = request.form.get('data')
    usuario_id = session['usuario_id']

    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM turma WHERE catequista_id=?", (usuario_id,))
    turma = cursor.fetchone()

    cursor.execute("SELECT id FROM crianca WHERE turma_id=?", (turma[0],))
    criancas = cursor.fetchall()

    for c in criancas:
        crianca_id = c[0]

        status = request.form.get(f"status_{crianca_id}")
        justificativa = request.form.get(f"justificativa_{crianca_id}")

        if status:
            cursor.execute("""
                INSERT INTO presenca (crianca_id,data,status,justificativa)
                VALUES (?,?,?,?)
            """, (crianca_id, data, status, justificativa))

    conn.commit()
    conn.close()

    return redirect('/catequista')


# 📊 RELATÓRIO
@app.route('/relatorio', methods=['GET', 'POST'])
def relatorio():
    if session.get("tipo") != "admin":
        return redirect('/login')

    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT id, nome FROM turma")
    turmas = cursor.fetchall()

    dados = []

    if request.method == 'POST':
        turma_id = request.form.get('turma_id')
        mes = request.form.get('mes')

        cursor.execute("SELECT id, nome FROM crianca WHERE turma_id=?", (turma_id,))
        criancas = cursor.fetchall()

        for c in criancas:
            cursor.execute("""
                SELECT status, justificativa
                FROM presenca
                WHERE crianca_id=? AND substr(data,1,7)=?
            """, (c[0], mes))

            registros = cursor.fetchall()

            presencas = 0
            faltas = 0
            justificativas = []

            for r in registros:
                if r[0] == "Presente":
                    presencas += 1
                else:
                    faltas += 1
                    if r[1]:
                        justificativas.append(r[1])

            total = presencas + faltas
            freq = round((presencas / total) * 100, 1) if total > 0 else 0

            dados.append((c[1], presencas, faltas, freq,
                          " | ".join(justificativas) if justificativas else "-"))

    conn.close()

    return render_template('relatorio.html', turmas=turmas, dados=dados)


# ✏️ EDITAR CRIANÇA
@app.route('/editar_crianca/<int:id>', methods=['GET', 'POST'])
def editar_crianca(id):
    if session.get("tipo") != "admin":
        return redirect('/login')

    conn = conectar()
    cursor = conn.cursor()

    if request.method == 'POST':
        cursor.execute("""
            UPDATE crianca
            SET nome=?, turma_id=?
            WHERE id=?
        """, (
            request.form['nome'],
            request.form['turma_id'],
            id
        ))

        conn.commit()
        conn.close()
        return redirect('/admin')

    cursor.execute("SELECT * FROM crianca WHERE id=?", (id,))
    crianca = cursor.fetchone()

    cursor.execute("SELECT id, nome FROM turma")
    turmas = cursor.fetchall()

    conn.close()

    return render_template('editar_crianca.html', crianca=crianca, turmas=turmas)


# ❌ EXCLUIR CRIANÇA
@app.route('/excluir_crianca/<int:id>')
def excluir_crianca(id):
    if session.get("tipo") != "admin":
        return redirect('/login')

    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM presenca WHERE crianca_id=?", (id,))
    cursor.execute("DELETE FROM crianca WHERE id=?", (id,))

    conn.commit()
    conn.close()

    return redirect('/admin')


if __name__ == '__main__':
app.run(host='0.0.0.0', port=10000)