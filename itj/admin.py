"""Painel protegido. Os gatilhos do Neon cuidam das versões e da auditoria."""

import hashlib
import hmac
import os
import re
import secrets
from functools import wraps

from flask import Blueprint, abort, redirect, render_template, request

from itj.core import (
    ADMIN_COOKIE,
    IS_VERCEL,
    all_rows,
    as_date,
    cents,
    choice,
    cookie,
    db,
    digest,
    field,
    number,
    one,
    today,
)
from itj.shop import norm
from itj.traffic import PERIODS, csv_file, limits, summary

admin = Blueprint("admin", __name__)
DIRECTIONS = {"income": "Receita", "expense": "Despesa"}
STATUSES = {"paid": "Liquidado", "pending": "Pendente", "cancelled": "Cancelado"}
PAYMENTS = {
    "pix": "Pix",
    "card": "Cartão",
    "cash": "Dinheiro",
    "transfer": "Transferência",
    "other": "Outro",
    "unknown": "A confirmar",
}


def token_hash():
    token = request.cookies.get(ADMIN_COOKIE, "")
    if re.fullmatch("[a-f0-9]{64}", token):
        return digest(token)


def authorized():
    token = token_hash()
    return bool(
        token
        and one(
            "SELECT 1 FROM itj_admin_sessions WHERE token_hash=%s AND expires_at>now()",
            (token,),
        )
    )


def restricted(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not authorized():
            return redirect("/admin?entrar=1", 303)
        return view(*args, **kwargs)

    return wrapper


HASH_FORMAT = re.compile(r"(?:scrypt[:$])?([a-fA-F0-9]{32,64})[:$]([a-fA-F0-9]{128})")


def valid_password(password, stored):
    # Formato scrypt já usado pela ITJ (salt em hexadecimal, chave de 64 bytes).
    parts = HASH_FORMAT.fullmatch(stored)
    if not parts or len(parts[1]) % 2:
        return False
    salt, expected = map(bytes.fromhex, parts.groups())
    result = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=64)
    return hmac.compare_digest(result, expected)


@admin.get("/admin.html")
@admin.get("/admin/")
def previous_url():
    return redirect("/admin", 308)


@admin.get("/admin")
def panel():
    if os.getenv("VERCEL_ENV") == "production" and (
        not os.getenv("ITJ_ADMIN_EMAIL", "").strip()
        or not HASH_FORMAT.fullmatch(os.getenv("ITJ_ADMIN_PASSWORD_HASH", "").strip())
    ):
        abort(503, "O acesso administrativo precisa de configuração.")
    if authorized():
        return redirect("/admin/estoque", 303)
    return render_template(
        "login.html", notice="Entre para continuar." if "entrar" in request.args else ""
    )


@admin.post("/admin/entrar")
def sign_in():
    user = os.getenv("ITJ_ADMIN_EMAIL", "").strip().casefold()
    stored = os.getenv("ITJ_ADMIN_PASSWORD_HASH", "").strip()
    if not user or not stored:
        abort(503, "O acesso administrativo não está configurado neste ambiente.")
    email = field("email", 254).casefold()
    password = request.form.get("password", "")
    if not 0 < len(password) <= 256 or "\x00" in password:
        abort(400, "Preencha os dados de acesso.")
    remote = (
        request.headers.get("x-vercel-forwarded-for", "").split(",")[0].strip()
        if IS_VERCEL
        else ""
    )
    remote = remote or request.remote_addr or "local"
    key = digest("itj-admin:" + remote)
    attempts = one(
        """INSERT INTO itj_admin_login_limits AS l(client_hash) VALUES(%s)
                ON CONFLICT(client_hash) DO UPDATE SET
                attempts=CASE WHEN l.window_start<=now()-interval '15 minutes' THEN 1 ELSE l.attempts+1 END,
                window_start=CASE WHEN l.window_start<=now()-interval '15 minutes' THEN now() ELSE l.window_start END
                RETURNING attempts""",
        (key,),
    )["attempts"]
    if attempts > 10:
        return (
            render_template(
                "login.html", notice="Muitas tentativas. Aguarde 15 minutos."
            ),
            429,
            {"Retry-After": "900"},
        )
    if not valid_password(password, stored) or not hmac.compare_digest(
        user.encode(), email.encode()
    ):
        return render_template("login.html", notice="E-mail ou senha incorretos."), 401
    raw = secrets.token_hex(32)
    with db().transaction():
        db().execute(
            "DELETE FROM itj_admin_sessions WHERE token_hash=%s OR expires_at<=now()",
            (token_hash(),),
        )
        db().execute(
            "DELETE FROM itj_admin_login_limits WHERE client_hash=%s OR window_start<now()-interval '1 day'",
            (key,),
        )
        db().execute(
            "INSERT INTO itj_admin_sessions(token_hash,expires_at) VALUES(%s,now()+interval '8 hours')",
            (digest(raw),),
        )
    res = redirect("/admin/estoque", 303)
    cookie(res, ADMIN_COOKIE, raw, 28800, True)
    return res


@admin.post("/admin/sair")
def sign_out():
    if token_hash():
        db().execute(
            "DELETE FROM itj_admin_sessions WHERE token_hash=%s", (token_hash(),)
        )
    res = redirect("/admin", 303)
    cookie(res, ADMIN_COOKIE, "", 0, True)
    return res


@admin.get("/admin/estoque")
@restricted
def inventory():
    rows = all_rows("SELECT * FROM products ORDER BY id")
    stats = [
        ("Produtos", len(rows)),
        ("Disponíveis", sum(bool(p["active"] and p["stock"]) for p in rows)),
        ("Esgotados", sum(p["active"] and p["stock"] == 0 for p in rows)),
        ("A confirmar", sum(p["active"] and p["stock"] is None for p in rows)),
    ]
    q = request.args.get("q", "")[:140]
    history = all_rows("""SELECT s.changed_at,p.name,s.previous_stock,s.new_stock FROM stock_movements s
                JOIN products p ON p.id=s.product_id ORDER BY s.id DESC LIMIT 100""")
    return render_template(
        "estoque.html",
        page="estoque",
        stats=stats,
        q=q,
        history=history,
        rows=[p for p in rows if norm(q) in norm(p["brand"] + " " + p["name"])],
        saved=request.args.get("salvo"),
    )


@admin.post("/admin/estoque")
@restricted
def save_product():
    pid = number("id")
    ver = number("version")
    if "stock" not in request.form:
        abort(400, "Informe a quantidade ou mantenha o campo em branco.")
    stock = number("stock", 0, 100000) if request.form["stock"].strip() else None
    values = (
        field("name", 140),
        field("brand", 100, False),
        cents("price", 10000000),
        number("discount", 0, 100),
        choice(field("discount_scope", 12), ("cash_pix", "cash")),
        field("family", 100),
        field("notes", 2000, False),
        stock,
        field("description", 1000, False),
        request.form.get("active") == "1",
        pid,
        ver,
    )
    updated = one(
        """UPDATE products SET name=%s,brand=%s,price_cents=%s,discount=%s,discount_scope=%s,family=%s,
            notes=%s,stock=%s,description=%s,active=%s WHERE id=%s AND version=%s RETURNING version""",
        values,
    )
    if not updated:
        abort(
            409,
            "O produto mudou desde a última consulta. Atualize o catálogo antes de salvar.",
        )
    return redirect(f"/admin/estoque?salvo={pid}#produto-{pid}", 303)


@admin.get("/admin/financeiro")
@restricted
def finance():
    now = today()
    month = request.args.get("mes", now.strftime("%Y-%m"))
    start, end = limits(as_date(month + "-01"), "month")
    direction = choice(request.args.get("tipo", ""), ["", *DIRECTIONS])
    status = choice(request.args.get("situacao", ""), ["", *STATUSES])
    entries = all_rows(
        "SELECT * FROM financial_entries WHERE entry_date>=%s AND entry_date<%s ORDER BY entry_date DESC,id DESC",
        (start, end),
    )
    history = all_rows(
        """SELECT h.changed_at,h.action,h.before_data,h.after_data FROM financial_entry_history h
            JOIN financial_entries e ON h.entry_id=e.id WHERE e.entry_date>=%s AND e.entry_date<%s ORDER BY h.id DESC LIMIT 50""",
        (start, end),
    )

    def total(d, s):
        return sum(
            x["amount_cents"]
            for x in entries
            if x["direction"] == d and x["status"] == s
        )

    inc, out = total("income", "paid"), total("expense", "paid")
    stats = [
        ("Receitas recebidas", inc),
        ("Despesas pagas", out),
        ("Saldo do mês", inc - out),
        ("A receber", total("income", "pending")),
        ("A pagar", total("expense", "pending")),
    ]
    edit = request.args.get("editar")
    current = next((x for x in entries if str(x["id"]) == edit), None)
    if edit and not current:
        abort(404)
    return render_template(
        "financeiro.html",
        page="financeiro",
        month=month,
        direction=direction,
        status=status,
        history=history,
        stats=stats,
        count=len(entries),
        directions=DIRECTIONS,
        statuses=STATUSES,
        payments=PAYMENTS,
        selected=current,
        default_date=now if start <= now < end else start,
        entries=[
            e
            for e in entries
            if (not direction or e["direction"] == direction)
            and (not status or e["status"] == status)
        ],
    )


@admin.post("/admin/financeiro")
@restricted
def save_finance():
    day = as_date(field("entry_date", 10))
    values = (
        choice(field("direction", 8), DIRECTIONS),
        field("description", 180),
        field("category", 100),
        cents("amount", 100000000),
        day,
        choice(field("status", 12), STATUSES),
        choice(field("payment_method", 16), PAYMENTS),
        field("notes", 2000, False),
    )
    if "id" in request.form:
        saved = one(
            """UPDATE financial_entries SET direction=%s,description=%s,category=%s,amount_cents=%s,entry_date=%s,
                status=%s,payment_method=%s,notes=%s WHERE id=%s AND version=%s RETURNING id""",
            values + (number("id"), number("version")),
        )
        if not saved:
            abort(
                409,
                "O lançamento mudou desde a última consulta. Atualize os dados antes de salvar.",
            )
    else:
        db().execute(
            """INSERT INTO financial_entries(direction,description,category,amount_cents,entry_date,status,payment_method,notes)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
            values,
        )
    return redirect(f"/admin/financeiro?mes={day:%Y-%m}&salvo=1", 303)


@admin.get("/admin/estatisticas")
@admin.get("/admin/estatisticas.csv")
@restricted
def reports():
    day = as_date(request.args.get("data", today().isoformat()))
    period = choice(request.args.get("periodo", "month"), PERIODS)
    report = summary(day, period)
    if request.path.endswith(".csv"):
        return csv_file(report)
    return render_template("estatisticas.html", page="estatisticas", **report)
