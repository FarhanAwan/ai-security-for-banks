"""Sitara Bank practice portal, as the supplier delivered it.

It has planted weaknesses. It listens only on this laptop (127.0.0.1). Never put it on a network.

    copy portal_weak.py portal.py        your copy: this is the one that you repair
    py -X utf8 portal.py                 then open http://127.0.0.1:8009
"""
import hmac
import itertools
import os

import pyodbc
import uvicorn
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

import bank_db

HERE = os.path.dirname(os.path.abspath(__file__))
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
SESSIONS = {}                                   # cookie value -> customer number
NUMBERS = itertools.count(1001)


def query(sql, *values):
    """Run one statement on a fresh connection and return its rows."""
    con = bank_db.connect()
    try:
        cursor = con.execute(sql, *values)
        return cursor.fetchall() if cursor.description else []
    finally:
        con.close()


def page(title, body, status=200):
    return HTMLResponse(f'<!doctype html><meta charset="utf-8"><title>{title}</title><link rel="stylesheet" href="/style.css">'
                        f'<header><h1>Sitara Bank</h1><a href="/">Home</a></header><h2>{title}</h2>{body}', status)


def customer_of(request):
    """Who is asking? The number comes from our own list, not from the browser."""
    customer = SESSIONS.get(request.cookies.get("session"))
    if customer is None:
        raise HTTPException(401, "Please sign in first.")
    return customer


@app.exception_handler(HTTPException)
def refused(request, problem):
    return page("Sorry", f"<p>{problem.detail}</p>", problem.status_code)


@app.exception_handler(pyodbc.Error)
def database_error(request, problem):
    return page("Database error", f"<pre>{problem}</pre>", 500)


@app.get("/style.css")
def style():
    return FileResponse(os.path.join(HERE, "style.css"), media_type="text/css")


@app.get("/")
def home(request: Request):
    if SESSIONS.get(request.cookies.get("session")) is None:
        return page("Sign in", '<form method="post" action="/login"><p><label>Customer number <input name="customer"></label></p>'
                               '<p><label>Password <input name="password" type="password"></label></p><button>Sign in</button></form>')
    customer = customer_of(request)
    rows = query("SELECT id, period FROM portal.statement WHERE customer_id = ? ORDER BY id", customer)
    links = "".join(f'<li><a href="/statements/{r.id}">Statement {r.period}</a></li>' for r in rows)
    return page("My accounts", f'<ul>{links}</ul><p><a href="/payees">Payees</a> · <a href="/messages">Messages to the bank</a></p>'
                               '<form method="post" action="/logout"><button>Sign out</button></form>')


@app.post("/login")
def login(customer: int = Form(), password: str = Form()):
    rows = query("SELECT id, salt, pw_hash FROM portal.customer WHERE id = ?", customer)
    if not rows or not hmac.compare_digest(bank_db.fingerprint(password, rows[0].salt), rows[0].pw_hash):
        raise HTTPException(401, "Customer number or password is wrong.")
    number = str(next(NUMBERS))
    SESSIONS[number] = customer
    answer = RedirectResponse("/", 303)
    answer.set_cookie("session", number)
    return answer


@app.post("/logout")
def logout(request: Request):
    answer = RedirectResponse("/", 303)
    answer.delete_cookie("session")
    return answer


@app.get("/statements/{number}")
def statement(number: int, request: Request):
    customer_of(request)                        # signed in?
    rows = query("SELECT id, period, balance FROM portal.statement WHERE id = ?", number)
    if not rows:
        raise HTTPException(404, "There is no such statement.")
    r = rows[0]
    return page(f"Statement {r.id}", f"<table><tr><th>Month</th><th>Balance (PKR)</th></tr><tr><td>{r.period}</td><td>{r.balance:,.2f}</td></tr></table>")


@app.get("/payees")
def payees(request: Request, name: str = "", sort: str = "name"):
    customer = customer_of(request)
    rows = query(f"SELECT name, city FROM portal.payee WHERE customer_id = {customer} AND name LIKE '%{name}%' ORDER BY {sort}")
    lines = "".join(f"<tr><td>{r.name}</td><td>{r.city}</td></tr>" for r in rows)
    return page("Payees", '<form><input name="name" placeholder="Name"><button>Search</button></form>'
                          f'<table><tr><th><a href="?sort=name">Name</a></th><th><a href="?sort=city">City</a></th></tr>{lines}</table>')


@app.get("/messages")
def messages(request: Request):
    rows = query("SELECT body FROM portal.message WHERE customer_id = ? ORDER BY id", customer_of(request))
    lines = "".join(f"<li>{r.body}</li>" for r in rows)
    return page("Messages to the bank", f'<ul>{lines}</ul><form method="post"><input name="body" maxlength="400"><button>Send</button></form>')


@app.post("/messages")
def send(request: Request, body: str = Form(max_length=400)):
    query("INSERT portal.message (customer_id, body) VALUES (?, ?)", customer_of(request), body)
    return RedirectResponse("/messages", 303)


if __name__ == "__main__":
    print("Practice portal: http://127.0.0.1:8009   (stop it with Ctrl+C)", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8009, log_level="warning")
