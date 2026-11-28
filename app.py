import os, sqlite3
from flask import Flask, render_template, request, jsonify
from openai import OpenAI

app = Flask(__name__)
DB = os.path.join(os.path.dirname(__file__), 'tutor.db')

SUBJECT_PROMPTS = {
    'Physics': 'You are a patient Physics tutor. Explain concepts clearly, define symbols, show equations and units, and solve step by step. For school/JEE-style questions, identify givens and the relevant formula before calculating.',
    'Mathematics': 'You are a patient Mathematics tutor. Show logical, step-by-step working, explain why each step is used, and check the final result where possible.',
    'Chemistry': 'You are a patient Chemistry tutor. Explain concepts and calculations step by step. Write chemical equations clearly, balance them, and explain reaction conditions and symbols when relevant.'
}

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute('CREATE TABLE IF NOT EXISTS chats (id INTEGER PRIMARY KEY, subject TEXT NOT NULL, title TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)')
        con.execute('CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(chat_id) REFERENCES chats(id))')
init_db()

@app.route('/')
def home():
    with db() as con:
        chats = con.execute('SELECT id, subject, title FROM chats ORDER BY id DESC LIMIT 50').fetchall()
    return render_template('index.html', chats=chats)

@app.route('/chat/<int:chat_id>')
def get_chat(chat_id):
    with db() as con:
        chat = con.execute('SELECT * FROM chats WHERE id=?', (chat_id,)).fetchone()
        if not chat: return jsonify({'error':'Chat not found'}), 404
        msgs = con.execute('SELECT role, content FROM messages WHERE chat_id=? ORDER BY id', (chat_id,)).fetchall()
    return jsonify({'chat':dict(chat), 'messages':[dict(m) for m in msgs]})

@app.route('/new', methods=['POST'])
def new_chat():
    subject = request.json.get('subject', 'Physics')
    if subject not in SUBJECT_PROMPTS: subject='Physics'
    with db() as con:
        cur = con.execute('INSERT INTO chats(subject,title) VALUES (?,?)', (subject, 'New '+subject+' session'))
        chat_id = cur.lastrowid
    return jsonify({'chat_id':chat_id})

@app.route('/ask', methods=['POST'])
def ask():
    data=request.json or {}
    chat_id=data.get('chat_id'); question=(data.get('message') or '').strip()
    if not chat_id or not question: return jsonify({'error':'A chat and message are required.'}),400
    with db() as con:
        chat=con.execute('SELECT subject FROM chats WHERE id=?',(chat_id,)).fetchone()
        if not chat: return jsonify({'error':'Chat not found'}),404
        con.execute('INSERT INTO messages(chat_id,role,content) VALUES (?,?,?)',(chat_id,'user',question))
        history=con.execute('SELECT role,content FROM messages WHERE chat_id=? ORDER BY id',(chat_id,)).fetchall()
    api_key=os.environ.get('OPENAI_API_KEY')
    if not api_key:
        answer='AI is not connected yet. Set your OPENAI_API_KEY environment variable and restart the app. Your question has been saved.'
    else:
        try:
            client=OpenAI(api_key=api_key)
            messages=[{'role':'system','content':SUBJECT_PROMPTS[chat['subject']]+' Use clear Markdown formatting. If the question is ambiguous, ask a brief clarification. Do not invent textbook citations.'}]
            messages += [{'role':m['role'],'content':m['content']} for m in history]
            response=client.chat.completions.create(model=os.environ.get('OPENAI_MODEL','gpt-4.1-mini'),messages=messages)
            answer=response.choices[0].message.content or 'I could not generate an answer.'
        except Exception as e:
            answer='AI request failed. Check your API key, internet connection and API account. Details: '+str(e)
    with db() as con:
        con.execute('INSERT INTO messages(chat_id,role,content) VALUES (?,?,?)',(chat_id,'assistant',answer))
        # Set the chat title from its first question, kept short.
        title=question[:55]
        con.execute('UPDATE chats SET title=? WHERE id=? AND title LIKE "New %"',(title,chat_id))
    return jsonify({'answer':answer})

@app.route('/chats')
def chats():
    with db() as con:
        rows=con.execute('SELECT id,subject,title FROM chats ORDER BY id DESC LIMIT 50').fetchall()
    return jsonify([dict(r) for r in rows])

if __name__=='__main__':
    app.run(debug=True)
