"""A vitrine é uma página pronta. Filtros e sacola usam formulários HTML."""

import re
import unicodedata
from urllib.parse import quote

from flask import Blueprint, abort, make_response, redirect, render_template, request

from itj.core import WHATSAPP, all_rows, choice, cookie, digest, money, number, one
from itj.traffic import privacy, register_visit

shop = Blueprint("shop", __name__)
BAG = "__Host-itj_bag"
METHODS = {"pix": "Pix", "card": "Cartão de crédito", "cash": "Dinheiro"}
ORDER = [20, 21, 22, 2, 3, 4, 5, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33]
EXHIBIT = """SELECT id,name,brand,price_cents,discount,discount_scope,family,notes,stock,
   description,source_url,version FROM products WHERE active ORDER BY id"""


def norm(value):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", value.casefold())
        if not unicodedata.combining(c)
    )


def message(text):
    return WHATSAPP + "?text=" + quote(text, safe="")


def products():
    rows = all_rows(EXHIBIT)
    for p in rows:
        p["title"] = (
            p["name"]
            if norm(p["name"]).startswith(norm(p["brand"]))
            else (p["brand"] + " " + p["name"]).strip()
        )
        p["image_path"] = f"/images/catalogue/{p['id']}.webp"
        p["discount_cents"] = (p["price_cents"] * p["discount"] + 50) // 100
        p["cash_price"] = p["price_cents"] - p["discount_cents"]
        p["availability"] = (
            "unknown" if p["stock"] is None else "yes" if p["stock"] else "no"
        )
        p["label"] = {
            "unknown": "Sob encomenda" if p["id"] == 31 else "Estoque a confirmar",
            "yes": "Disponível",
            "no": "Esgotado",
        }[p["availability"]]
        p["direct"] = message(
            f"Olá, ITJ Perfumaria! Tenho interesse em {p['title']} — {money(p['price_cents'])}"
        )
        p["source_url"] = (
            p["source_url"] if (p["source_url"] or "").startswith("https://") else ""
        )
    return rows


def read_bag():
    # O navegador guarda apenas IDs e quantidades. Recalculamos os valores no servidor.
    raw = request.cookies.get(BAG, "")
    if not re.fullmatch(
        r"[1-9]\d{0,8}-[1-9]\d?(?:\.[1-9]\d{0,8}-[1-9]\d?){0,99}", raw, re.ASCII
    ):
        return {}
    return {int(k): int(v) for k, v in (item.split("-") for item in raw.split("."))}


@shop.get("/api/stock")
def stock():
    return [
        {
            k: v
            for k, v in p.items()
            if k
            not in (
                "version",
                "direct",
                "title",
                "cash_price",
                "discount_cents",
                "availability",
                "label",
            )
        }
        for p in products()
    ]


@shop.get("/api/health")
def health():
    one("SELECT 1 FROM products LIMIT 1")
    return {"ok": True}


@shop.get("/index.html")
def index():
    return redirect("/", 308)


@shop.get("/")
def home():
    args = request.args
    rows = products()
    q = args.get("q", "").strip()[:140]
    brand = args.get("marca", "")
    family = args.get("familia", "")
    available = args.get("estoque", "")
    promo = args.get("promo") == "1"
    mode = args.get("ordem", "")
    selected = [
        p
        for p in rows
        if (not promo or p["discount"] > 0)
        and (not brand or p["brand"] == brand)
        and (not family or p["family"] == family)
        and (not available or p["availability"] == available)
        and norm(q)
        in norm(
            " ".join(p[k] for k in ("name", "brand", "family", "notes", "description"))
        )
    ]
    sorting = {
        "new": lambda p: -p["id"],
        "asc": lambda p: p["price_cents"],
        "desc": lambda p: -p["price_cents"],
        "name": lambda p: norm(p["title"]),
    }
    selected.sort(
        key=sorting.get(
            mode, lambda p: ORDER.index(p["id"]) if p["id"] in ORDER else 100 + p["id"]
        )
    )
    response = make_response(
        render_template(
            "loja.html",
            products=selected,
            q=q,
            brand=brand,
            family=family,
            available=available,
            mode=mode,
            promo=promo,
            brands=sorted({p["brand"] for p in rows if p["brand"]}, key=norm),
            families=sorted({p["family"] for p in rows if p["family"]}, key=norm),
            count=sum(read_bag().values()),
            privacy=privacy(),
            filters=bool(brand or family or available or q),
        )
    )
    # Filtrar por marca, preço ou texto não cria uma nova visita.
    if (
        not {
            "q",
            "marca",
            "estoque",
            "familia",
            "ordem",
            "promo",
            "privacidade",
        }.intersection(args)
        and request.method == "GET"
    ):
        register_visit(response)
    return response


@shop.post("/privacidade")
def preference():
    return privacy(choice(request.form.get("escolha"), ("sim", "nao")))


def order(payment):
    cart = read_bag()
    available = {p["id"]: p for p in products()} if cart else {}
    lines = []
    subtotal = discount = 0
    valid = bool(cart)
    versions = []
    for k, qty in cart.items():
        p = available.get(k)
        ok = bool(p and (p["stock"] is None or qty <= p["stock"]))
        valid = valid and ok
        value = p["price_cents"] * qty if p else 0
        subtotal += value
        if p and (
            payment == "cash"
            or (payment == "pix" and p["discount_scope"] == "cash_pix")
        ):
            discount += p["discount_cents"] * qty
        lines.append({"id": k, "p": p, "qty": qty, "ok": ok, "value": value})
        versions.append((k, qty, p["version"] if p else None))
    return {
        "lines": lines,
        "valid": valid,
        "total": subtotal - discount,
        "subtotal": subtotal,
        "discount": discount,
        "payment": payment,
        "revision": digest(repr((versions, payment))),
    }


@shop.get("/sacola")
def bag():
    payment = choice(request.args.get("pagamento", "pix"), METHODS)
    notices = {
        "limite": "Essa quantidade não está disponível. Ajuste sua sacola.",
        "atualizar": "O preço ou o estoque mudou. Confira os itens e o total antes de continuar.",
    }
    return render_template(
        "sacola.html",
        **order(payment),
        count=sum(read_bag().values()),
        methods=METHODS,
        notice=notices.get(request.args.get("aviso")),
    )


@shop.post("/sacola")
def update_bag():
    cart = read_bag()
    action = choice(request.form.get("acao"), ("mais", "menos", "remover", "limpar"))
    method = choice(request.form.get("pagamento", "pix"), METHODS)
    if action == "limpar":
        cart = {}
    else:
        key = number("id")
        if action == "mais":
            p = one("SELECT stock FROM products WHERE id=%s AND active", (key,))
            qty = cart.get(key, 0) + 1
            if (
                not p
                or (key not in cart and len(cart) >= 100)
                or qty > 99
                or (p["stock"] is not None and qty > p["stock"])
            ):
                return redirect(f"/sacola?pagamento={method}&aviso=limite", 303)
            cart[key] = qty
        elif action == "menos" and cart.get(key, 0) > 1:
            cart[key] -= 1
        else:
            cart.pop(key, None)
    res = redirect("/sacola?pagamento=" + method, 303)
    cookie(
        res, BAG, ".".join(f"{k}-{v}" for k, v in cart.items()), 604800 if cart else 0
    )
    return res


@shop.post("/pedido")
def checkout():
    method = choice(request.form.get("pagamento"), METHODS)
    o = order(method)
    if not o["valid"] or o["revision"] != request.form.get("revisao"):
        return redirect(f"/sacola?pagamento={method}&aviso=atualizar", 303)
    lines = ["Olá, ITJ Perfumaria! Gostaria de confirmar este pedido."]
    for line in o["lines"]:
        p = line["p"]
        lines.append(
            f"{line['qty']} × {p['title']} | {money(p['price_cents'])} por unidade | {money(line['value'])}"
        )
    lines.extend(
        [
            "Pagamento por " + METHODS[method],
            "Subtotal " + money(o["subtotal"]),
            "Desconto " + money(o["discount"]),
            "Total estimado " + money(o["total"]),
            "Por favor, confirmem disponibilidade, entrega e forma de pagamento. Obrigado!",
        ]
    )
    target = message("\n".join(lines))
    if len(target) > 7900:
        abort(
            400,
            "O pedido é muito longo para o WhatsApp. Divida os itens em duas sacolas.",
        )
    return redirect(target, 303)
