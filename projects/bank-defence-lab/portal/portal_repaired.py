"""Sitara Bank practice portal, repaired. Compare it with your own portal.py, not before you tried.

    py -X utf8 portal_repaired.py        then open http://127.0.0.1:8009
"""
import hmac
import os
import secrets
import time
from html import escape

import pyodbc
import uvicorn
from fastapi import FastAPI, Form, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

import bank_db

HERE = os.path.dirname(os.path.abspath(__file__))
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
SESSIONS = {}                                   # cookie value -> [customer number, time of the last request]
IDLE_SECONDS = 15 * 60
BIGGEST = 2**31 - 1                              # the largest int of SQL Server: a longer number can't be a record of ours
SORT = {"name": "name", "city": "city"}         # a column name can't be a parameter, so it is chosen from this list
RULES = "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"


def query(sql, *values):
    """Run one statement on a fresh connection, with the few rights of portal_app, and return its rows."""
    con = bank_db.connect()
    try:
        con.execute("EXECUTE AS USER = 'portal_app' WITH NO REVERT")
        cursor = con.execute(sql, *values)
        return cursor.fetchall() if cursor.description else []
    finally:
        con.close()


def audit(action, customer=None, record=None, detail=None):
    query("INSERT portal.audit (customer_id, action, record_id, detail) VALUES (?, ?, ?, ?)", customer, action, record, detail)


def page(title, body, status=200):
    return HTMLResponse(f'<!doctype html><meta charset="utf-8"><title>{escape(title)}</title><link rel="stylesheet" href="/style.css">'
                        f'<header><h1>Sitara Bank</h1><a href="/">Home</a></header><h2>{escape(title)}</h2>{body}', status,
                        headers={"Content-Security-Policy": RULES, "Cache-Control": "no-store"})


def customer_of(request):
    """Who is asking? The number comes from our own list, not from the browser. An old session ends here."""
    value = request.cookies.get("session")
    session = SESSIONS.get(value)
    if session and time.time() - session[1] > IDLE_SECONDS:
        del SESSIONS[value]
        session = None
    if session is None:
        raise HTTPException(401, "Please sign in first.")
    session[1] = time.time()
    return session[0]


@app.exception_handler(HTTPException)
def refused(request, problem):
    return page("Sorry", f"<p>{escape(str(problem.detail))}</p>", problem.status_code)


@app.exception_handler(RequestValidationError)
def does_not_fit(request, problem):
    return page("Sorry", "<p>This input doesn't fit.</p>", 400)      # FastAPI's own answer lists field names and types


@app.exception_handler(pyodbc.Error)
def database_error(request, problem):
    number = secrets.token_hex(4)               # the customer gets a number, the details stay in the bank
    try:
        audit("database_error", detail=f"{number} {request.url.path} {problem}"[:1000])
    except pyodbc.Error:
        print("no audit possible, error", number, flush=True)
    return page("Sorry", f"<p>Something went wrong. Please call us and say this number: {number}</p>", 500)


@app.get("/style.css")
def style():
    return FileResponse(os.path.join(HERE, "style.css"), media_type="text/css")


@app.get("/")
def home(request: Request):
    try:
        customer = customer_of(request)
    except HTTPException:
        return page("Sign in", '<form method="post" action="/login"><p><label>Customer number <input name="customer"></label></p>'
                               '<p><label>Password <input name="password" type="password"></label></p><button>Sign in</button></form>')
    rows = query("SELECT id, period FROM portal.statement WHERE customer_id = ? ORDER BY id", customer)
    links = "".join(f'<li><a href="/statements/{r.id}">Statement {escape(r.period)}</a></li>' for r in rows)
    return page("My accounts", f'<ul>{links}</ul><p><a href="/payees">Payees</a> · <a href="/messages">Messages to the bank</a></p>'
                               '<form method="post" action="/logout"><button>Sign out</button></form>')


@app.post("/login")
def login(request: Request, customer: int = Form(ge=1, le=BIGGEST), password: str = Form(max_length=200)):
    rows = query("SELECT id, salt, pw_hash FROM portal.customer WHERE id = ?", customer)
    salt, wanted = (rows[0].salt, rows[0].pw_hash) if rows else (bytes(16), bytes(32))
    fits = hmac.compare_digest(bank_db.fingerprint(password, salt), wanted)     # also for unknown numbers: a quick "no" would tell who is a customer
    if not rows or not fits:
        audit("login_failed", customer)
        raise HTTPException(401, "Customer number or password is wrong.")
    SESSIONS.pop(request.cookies.get("session"), None)
    value = secrets.token_urlsafe(32)           # 256 random bits: nobody counts up to the next customer
    SESSIONS[value] = [customer, time.time()]
    answer = RedirectResponse("/", 303)
    answer.set_cookie("session", value, httponly=True, secure=True, samesite="lax", path="/")
    return answer


@app.post("/logout")
def logout(request: Request):
    SESSIONS.pop(request.cookies.get("session"), None)     # ends here in the bank, not only in the browser
    answer = RedirectResponse("/", 303)
    answer.delete_cookie("session", httponly=True, secure=True, samesite="lax", path="/")
    return answer


@app.get("/statements/{number}")
def statement(request: Request, number: int = Path(ge=1, le=BIGGEST)):
    customer = customer_of(request)
    rows = query("SELECT id, period, balance FROM portal.statement WHERE id = ? AND customer_id = ?", number, customer)
    if not rows:
        audit("statement_refused", customer, number)
        raise HTTPException(404, "There is no such statement.")
    r = rows[0]
    return page(f"Statement {r.id}", f"<table><tr><th>Month</th><th>Balance (PKR)</th></tr><tr><td>{escape(r.period)}</td><td>{r.balance:,.2f}</td></tr></table>")


@app.get("/payees")
def payees(request: Request, name: str = Query("", max_length=60), sort: str = "name"):
    customer = customer_of(request)
    if sort not in SORT:
        raise HTTPException(400, "This list can't be sorted like that.")
    rows = query(f"SELECT name, city FROM portal.payee WHERE customer_id = ? AND name LIKE '%' + ? + '%' ORDER BY {SORT[sort]}", customer, name)
    lines = "".join(f"<tr><td>{escape(r.name)}</td><td>{escape(r.city)}</td></tr>" for r in rows)
    return page("Payees", '<form><input name="name" placeholder="Name"><button>Search</button></form>'
                          f'<table><tr><th><a href="?sort=name">Name</a></th><th><a href="?sort=city">City</a></th></tr>{lines}</table>')


@app.get("/messages")
def messages(request: Request):
    rows = query("SELECT body FROM portal.message WHERE customer_id = ? ORDER BY id", customer_of(request))
    lines = "".join(f"<li>{escape(r.body)}</li>" for r in rows)
    return page("Messages to the bank", f'<ul>{lines}</ul><form method="post"><input name="body" maxlength="400"><button>Send</button></form>')


@app.post("/messages")
def send(request: Request, body: str = Form(max_length=400)):
    customer = customer_of(request)
    if len(body.encode("utf-16-le", "replace")) > 800:      # nvarchar(400) counts 2 bytes each, and an emoji needs two of them
        raise HTTPException(400, "This message is too long.")
    query("INSERT portal.message (customer_id, body) VALUES (?, ?)", customer, body)
    return RedirectResponse("/messages", 303)


if __name__ == "__main__":
    print("Practice portal: http://127.0.0.1:8009   (stop it with Ctrl+C)", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8009, log_level="warning")
