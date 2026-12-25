"""Conexão PostgreSQL, validação dos formulários e regras de transporte."""

import hashlib
import os
import re
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import certifi
import psycopg
from flask import abort, g, redirect, render_template, request
from psycopg.rows import dict_row

SP = ZoneInfo("America/Sao_Paulo")
ADMIN_COOKIE = "__Host-itj_admin"
IS_VERCEL = os.getenv("VERCEL") == "1"
WHATSAPP = "https://wa.me/5521994310844"


def db():
    if "pg" not in g:
        url = os.environ.get("DATABASE_URL")
        if not url:
            abort(503, "A conexão da loja ainda não está configurada.")
        ssl = {"sslmode": "verify-full", "sslrootcert": certifi.where()}
        if not IS_VERCEL and os.getenv("ITJ_LOCAL_TEST") == "1":
            from psycopg.conninfo import conninfo_to_dict

            params = conninfo_to_dict(url)
            if params.get("host") == "127.0.0.1" and params.get("dbname") == "itj_test":
                ssl = {"sslmode": "disable"}
        g.pg = psycopg.connect(
            url,
            **ssl,
            connect_timeout=8,
            autocommit=True,
            row_factory=dict_row,
            prepare_threshold=None,
        )
    return g.pg


def all_rows(sql, args=()):
    return db().execute(sql, args).fetchall()


def one(sql, args=()):
    return db().execute(sql, args).fetchone()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def cookie(response, key, value, age, strict=False):
    response.set_cookie(
        key,
        value,
        max_age=age,
        path="/",
        secure=True,
        httponly=True,
        samesite="Strict" if strict else "Lax",
    )


def field(name, limit, required=True):
    value = request.form.get(name, "").strip()
    if len(value) > limit or "\x00" in value or (required and not value):
        abort(400, "Confira os campos obrigatórios e o tamanho dos textos.")
    return value


def number(name, lo=1, hi=2147483647):
    value = field(name, 10)
    if not re.fullmatch(r"[0-9]+", value) or not lo <= int(value) <= hi:
        abort(400, "Confira o valor numérico informado.")
    return int(value)


def choice(value, options):
    if value not in options:
        abort(400, "Selecione uma das opções disponíveis.")
    return value


def cents(name, limit):
    raw = field(name, 12).replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,2})?", raw):
        abort(400, "Informe o valor em reais com até duas casas decimais.")
    value = int(Decimal(raw) * 100)
    if not 1 <= value <= limit:
        abort(400, "Valor fora dos limites permitidos.")
    return value


def money(value):
    return (
        "R$ " + f"{value // 100:,}".replace(",", ".") + f",{value % 100:02d}"
        if value >= 0
        else "−" + money(-value)
    )


def today():
    return datetime.now(SP).date()


def as_date(value):
    try:
        if re.fullmatch(r"20\d\d-\d\d-\d\d", value or ""):
            return date.fromisoformat(value)
    except ValueError:
        pass
    abort(400, "Data inválida.")


def configure(app):
    hosts = {"itj-perfumaria.vercel.app", "itj-perfumaria-josegmontezano.vercel.app"}
    hosts.update(
        os.getenv(k, "")
        for k in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL")
    )
    hosts.update(os.getenv("ITJ_DOMAINS", "").split(","))
    if not IS_VERCEL:
        hosts.update(("localhost", "127.0.0.1"))
    app.config.update(
        MAX_CONTENT_LENGTH=32768,
        TRUSTED_HOSTS=sorted(h.strip() for h in hosts if h.strip()),
    )
    app.jinja_env.filters["brl"] = money
    app.jinja_env.filters["localtime"] = lambda x: x.astimezone(SP).strftime(
        "%d/%m/%Y %H:%M"
    )
    app.jinja_env.globals.update(wa=WHATSAPP)
    app.jinja_env.trim_blocks = True
    app.jinja_env.lstrip_blocks = True

    @app.before_request
    def protect():
        host = request.host
        secure = request.is_secure
        if IS_VERCEL:
            secure = (
                request.headers.get("X-Forwarded-Proto", request.scheme)
                .split(",")[0]
                .strip()
                == "https"
            )
        if not secure:
            if request.method not in ("GET", "HEAD"):
                abort(403, "Use uma conexão HTTPS.")
            return redirect(
                "https://" + host + request.full_path.removesuffix("?"), 308
            )
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            if (
                request.headers.get("Origin") != "https://" + host
                or request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"
            ):
                abort(403, "Origem não autorizada.")
            if request.mimetype not in (
                "application/x-www-form-urlencoded",
                "multipart/form-data",
            ):
                abort(415)

    @app.teardown_appcontext
    def close_db(_):
        conn = g.pop("pg", None)
        if conn is not None:
            conn.close()

    @app.after_request
    def security(response):
        response.headers.update(
            {
                "Cache-Control": "private, no-store, max-age=0",
                "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
                "X-Frame-Options": "DENY",
                "X-Content-Type-Options": "nosniff",
                "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
                "Referrer-Policy": "strict-origin-when-cross-origin",
                "Content-Security-Policy": "default-src 'none'; script-src 'none'; style-src 'self'; img-src 'self' data:; font-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self' https://wa.me https://*.whatsapp.com; upgrade-insecure-requests",
            }
        )
        return response

    @app.errorhandler(psycopg.Error)
    def database_error(exc):
        app.logger.error("PostgreSQL indisponível (%s)", type(exc).__name__)
        return render_template(
            "erro.html",
            text="O banco da loja está temporariamente indisponível. Tente novamente em instantes.",
        ), 503

    from werkzeug.exceptions import HTTPException

    @app.errorhandler(HTTPException)
    def problem(exc):
        texts = {
            404: "Esta página não foi encontrada.",
            405: "Ação inválida.",
            413: "O formulário é muito grande.",
            415: "Formato inválido.",
            500: "Não foi possível concluir esta operação.",
        }
        return render_template(
            "erro.html", text=texts.get(exc.code, exc.description)
        ), exc.code
