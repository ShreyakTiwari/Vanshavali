from flask import Flask, request, render_template, redirect, url_for, jsonify
import sqlite3
import os
import pandas as pd

DB_PATH = 'data.db'

app = Flask(__name__)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    if os.path.exists(DB_PATH):
        return
    conn = get_db()
    c = conn.cursor()
    c.execute('''
    CREATE TABLE families (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE
    )
    ''')
    c.execute('''
    CREATE TABLE individuals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id TEXT,
        name TEXT,
        sex TEXT,
        father_person_id TEXT,
        family_id INTEGER,
        FOREIGN KEY(family_id) REFERENCES families(id)
    )
    ''')
    conn.commit()
    conn.close()


init_db()


@app.route('/')
def index():
    conn = get_db()
    families = conn.execute('SELECT * FROM families').fetchall()
    conn.close()
    return render_template('index.html', families=families)


@app.route('/upload', methods=['POST'])
def upload():
    family_name = request.form.get('family_name') or 'Unnamed'
    file = request.files.get('file')
    if not file:
        return 'No file uploaded', 400

    # load into pandas (support xlsx and csv)
    try:
        if file.filename.lower().endswith('.csv'):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)
    except Exception as e:
        return f'Failed to read file: {e}', 400

    # expected columns: person_id, name, sex (M/F), father_person_id
    expected = {'person_id', 'name', 'sex'}
    if not expected.issubset(set(df.columns.str.lower())):
        return 'Template missing required columns: person_id,name,sex', 400

    # Normalize column names
    cols = {c.lower(): c for c in df.columns}

    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT OR IGNORE INTO families(name) VALUES(?)', (family_name,))
    conn.commit()
    family_id = c.execute('SELECT id FROM families WHERE name=?', (family_name,)).fetchone()['id']

    # insert individuals
    for _, row in df.iterrows():
        pid = str(row[cols['person_id']]).strip()
        name = str(row[cols['name']]).strip()
        sex = str(row[cols['sex']]).strip().upper()
        father = None
        if 'father_person_id' in cols:
            father = str(row[cols['father_person_id']]).strip()
            if father == 'nan' or father == '':
                father = None

        c.execute('''INSERT INTO individuals(person_id, name, sex, father_person_id, family_id)
                     VALUES(?,?,?,?,?)''', (pid, name, sex, father, family_id))

    conn.commit()
    conn.close()
    return redirect(url_for('index'))


@app.route('/api/families')
def api_families():
    conn = get_db()
    rows = conn.execute('SELECT * FROM families').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route('/api/individuals')
def api_individuals():
    family_id = request.args.get('family_id')
    if not family_id:
        return jsonify([])
    conn = get_db()
    rows = conn.execute('SELECT * FROM individuals WHERE family_id=?', (family_id,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route('/api/paternal_ancestors')
def api_paternal_ancestors():
    individual_pid = request.args.get('individual_id')
    generations = int(request.args.get('generations') or 10)
    if not individual_pid:
        return jsonify({'error': 'missing individual_id'}), 400

    conn = get_db()
    c = conn.cursor()
    # find starting individual by person_id
    cur = c.execute('SELECT * FROM individuals WHERE person_id=?', (individual_pid,)).fetchone()
    if not cur:
        conn.close()
        return jsonify({'error': 'individual not found'}), 404

    nodes = []
    edges = []

    def add_node(r):
        nodes.append({'id': r['person_id'], 'label': f"{r['name']}\n({r['person_id']})", 'group': 'M' if r['sex']=='M' else 'F'})

    # add starting node
    start = dict(cur)
    add_node(start)

    current = start
    gen = 0
    while current.get('father_person_id') and gen < generations:
        father_pid = current.get('father_person_id')
        father = c.execute('SELECT * FROM individuals WHERE person_id=?', (father_pid,)).fetchone()
        if not father:
            break
        father = dict(father)
        add_node(father)
        edges.append({'from': father['person_id'], 'to': current['person_id']})
        current = father
        gen += 1

    conn.close()
    return jsonify({'nodes': nodes, 'edges': edges})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
