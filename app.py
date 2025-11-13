from flask import Flask, request, jsonify, g
from flask_cors import CORS
import sqlite3
import requests
import os
from datetime import datetime
from urllib.parse import urlencode

DATABASE = 'polls.db'

app = Flask(__name__)
CORS(app)
app.config.from_prefixed_env()

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

# Helper DB functions
def query_db(query, args=(), one=False):
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

def execute_db(query, args=()):
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    return cur.lastrowid

# Book search proxy (Google Books or Open Library)
@app.route('/api/search_books')
def search_books():
    q = request.args.get('q')
    if not q:
        return jsonify([])
    provider = os.getenv('BOOK_API','google')
    if provider == 'openlibrary':
        url = f'https://openlibrary.org/search.json?{urlencode({"q":q})}'
        r = requests.get(url)
        data = r.json()
        results = []
        for doc in data.get('docs',[])[:20]:
            results.append({
                'title': doc.get('title'),
                'authors': doc.get('author_name',[]),
                'isbn': (doc.get('isbn') or [None])[0],
                'thumbnail': f'https://covers.openlibrary.org/b/isbn/{(doc.get("isbn") or [None])[0]}-M.jpg' if doc.get('isbn') else None,
                'avg_rating': None,
                'source':'openlibrary'
            })
        return jsonify(results)
    else:
        # Google Books
        key = os.getenv('GOOGLE_BOOKS_API_KEY','')
        params = {'q': q, 'maxResults': 20}
        if key: params['key']=key
        r = requests.get('https://www.googleapis.com/books/v1/volumes', params=params)
        data = r.json()
        items = data.get('items',[])[:20]
        results = []
        for it in items:
            info = it.get('volumeInfo',{})
            industry = info.get('industryIdentifiers',[])
            isbn = None
            for ident in industry:
                if ident.get('type','').startswith('ISBN'):
                    isbn = ident.get('identifier'); break
            results.append({
                'title': info.get('title'),
                'authors': info.get('authors',[]),
                'isbn': isbn,
                'thumbnail': (info.get('imageLinks') or {}).get('thumbnail'),
                'avg_rating': info.get('averageRating'),
                'source':'google'
            })
        return jsonify(results)

# Poll CRUD
@app.route('/api/polls', methods=['POST'])
def create_poll():
    body = request.get_json()
    title = body.get('title')
    books = body.get('books', [])
    if not title or not books:
        return jsonify({'error':'title and books required'}),400
    pid = execute_db('INSERT INTO polls (title) VALUES (?)', (title,))
    for b in books:
        execute_db('INSERT INTO poll_books (poll_id,title,authors,isbn,thumbnail,avg_rating,source) VALUES (?,?,?,?,?,?,?)',
                   (pid, b.get('title'), ', '.join(b.get('authors') or []), b.get('isbn'), b.get('thumbnail'), b.get('avg_rating'), b.get('source')))
    return jsonify({'poll_id': pid})

@app.route('/api/polls/<int:poll_id>', methods=['GET'])
def get_poll(poll_id):
    poll = query_db('SELECT * FROM polls WHERE id=?', (poll_id,), one=True)
    if not poll: return jsonify({'error':'not found'}),404
    books = query_db('SELECT * FROM poll_books WHERE poll_id=?', (poll_id,))
    books_list = [dict(b) for b in books]
    votes = query_db('SELECT * FROM votes WHERE poll_id=?', (poll_id,))
    return jsonify({'poll':dict(poll),'books':books_list,'votes':[dict(v) for v in votes]})

@app.route('/api/polls/<int:poll_id>/vote', methods=['POST'])
def vote(poll_id):
    body = request.get_json()
    voter = body.get('voter') or 'anonymous'
    b1,b2,b3 = body.get('book1'), body.get('book2'), body.get('book3')
    if not (b1 and b2 and b3):
        return jsonify({'error':'three ranked book IDs required'}),400
    execute_db('INSERT INTO votes (poll_id,voter_name,book1,book2,book3) VALUES (?,?,?,?,?)',(poll_id,voter,b1,b2,b3))
    return jsonify({'ok':True})

# Close poll and compute winner using Borda count (3 pts,2 pts,1 pt)
@app.route('/api/polls/<int:poll_id>/close', methods=['POST'])
def close_poll(poll_id):
    execute_db('UPDATE polls SET is_open=0 WHERE id=?',(poll_id,))
    # compute
    books = query_db('SELECT id FROM poll_books WHERE poll_id=?',(poll_id,))
    ids = [b['id'] for b in books]
    scores = {i:0 for i in ids}
    votes = query_db('SELECT * FROM votes WHERE poll_id=?',(poll_id,))
    for v in votes:
        # b1 best
        if v['book1'] in scores: scores[v['book1']]+=3
        if v['book2'] in scores: scores[v['book2']]+=2
        if v['book3'] in scores: scores[v['book3']]+=1
    # pick winner
    winner_id = max(scores.items(), key=lambda kv: kv[1])[0] if scores else None
    winner = query_db('SELECT * FROM poll_books WHERE id=?',(winner_id,), one=True) if winner_id else None
    return jsonify({'winner': dict(winner) if winner else None, 'scores': scores})

if __name__=='__main__':
    # init DB if missing
    if not os.path.exists(DATABASE):
        with app.app_context():
            with open('schema.sql') as f:
                get_db().executescript(f.read())

    app.run(host='0.0.0.0', port=5000, debug=True)
