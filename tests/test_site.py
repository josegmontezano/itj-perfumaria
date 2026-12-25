"""Testes locais. A integração exige uma base temporária itj_test em 127.0.0.1."""

import hashlib
import os
import re
import secrets
from datetime import date
from urllib.parse import unquote

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

from app import app
from itj.core import money
from itj.traffic import limits

HOST = "https://localhost"


def test_dates_and_brl():
    assert money(123456) == "R$ 1.234,56"
    assert money(-134) == "−R$ 1,34"
    assert limits(date(2024, 2, 15), "half") == (date(2024, 2, 1), date(2024, 2, 16))
    assert limits(date(2024, 2, 16), "half") == (date(2024, 2, 16), date(2024, 3, 1))
    assert limits(date(2025, 12, 31), "month")[1] == date(2026, 1, 1)
    assert limits(date(2026, 12, 31), "year") == (date(2026, 1, 1), date(2027, 1, 1))


def test_security():
    c = app.test_client()
    r = c.get("/?q=Obsidian", base_url="http://localhost")
    assert r.status_code == 308 and r.location == HOST + "/?q=Obsidian"
    for ref in ("http://localhost", "https://outro.invalid", "null", ""):
        r = c.post(
            "/sacola",
            data={"acao": "mais", "id": "2"},
            base_url=HOST,
            headers={"Origin": ref},
        )
        assert r.status_code == 403
    r = c.get("/admin/estoque", base_url=HOST)
    assert r.status_code == 303 and r.location.startswith("/admin?")
    assert (
        "no-store" in r.headers["Cache-Control"]
        and "max-age" in r.headers["Strict-Transport-Security"]
    )
    assert c.get("/admin/estatisticas.csv", base_url=HOST).status_code == 303


@pytest.fixture
def client(monkeypatch):
    if os.getenv("ITJ_LOCAL_TEST") != "1" or os.getenv("VERCEL"):
        pytest.skip("Integração somente em PostgreSQL local isolado.")
    url = os.environ["DATABASE_URL"]
    cfg = conninfo_to_dict(url)
    assert (
        cfg["host"] == "127.0.0.1"
        and cfg["dbname"] == "itj_test"
        and not cfg.get("service")
        and not cfg.get("hostaddr")
    )
    password = secrets.token_urlsafe(24)
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=64)
    email = "teste@example.invalid"
    monkeypatch.setenv("ITJ_ADMIN_EMAIL", email)
    monkeypatch.setenv("ITJ_ADMIN_PASSWORD_HASH", salt.hex() + ":" + key.hex())
    monkeypatch.setitem(app.config, "TESTING", True)
    c = app.test_client()

    def get(path):
        return c.get(
            path, base_url=HOST, headers={"User-Agent": "Mozilla/5.0 (Android Mobile)"}
        )

    def post(path, **form):
        return c.post(path, base_url=HOST, data=form, headers={"Origin": HOST})

    def login():
        response = post("/admin/entrar", email=email, password=password)
        assert response.status_code == 303
        assert all(
            x in response.headers["Set-Cookie"]
            for x in ["__Host-itj_admin", "Secure", "HttpOnly", "SameSite=Strict"]
        )

    with psycopg.connect(url, autocommit=True) as con:
        # O roteiro de testes usa somente a cópia gerada pelos dois SQLs do projeto.
        assert con.execute("SELECT current_database()").fetchone()[0] == "itj_test"
        yield get, post, login, con


def test_pages_and_links(client):
    get, post, _, con = client
    paths = ["/", "/produtos", "/lancamentos", "/promocoes", "/sobre", "/contato"]
    titles = set()
    for path in paths:
        response = get(path)
        assert response.status_code == 200
        html = response.text
        titles.add(re.search("<title>(.*?)</title>", html)[1])
        assert len(re.findall(r"<h1(?:>| )", html)) == 1
        nav = html.split('<nav class="store-tabs"', 1)[1].split("</nav>", 1)[0]
        assert re.findall('href="([^"]*)"', nav) == paths
        assert nav.count('aria-current="page"') == 1
        assert re.search(
            'href="' + path + '" data-menu="[a-z]+" aria-current="page"', nav
        )
        assert '<form action="/produtos"' in html
        assert ('id="products"' in html) == (path in paths[1:4])
        assert ('class="wrap welcome-banner"' in html) == (path == "/")
        assert ('class="story"' in html) == (path == "/sobre")
        assert ('class="contact-topics"' in html) == (path == "/contato")
        assert 'href="/#' not in html and "<script" not in html
    assert len(titles) == 6
    assert get("/contato").text.count("https://wa.me/5521994310844?text=") == 3
    assert get("/?q=Obsidian").location == "/produtos?q=Obsidian"
    assert get("/?ordem=new").location == "/lancamentos"
    assert get("/?promo=1&marca=Rayhaan").location == "/promocoes?marca=Rayhaan"
    result = post("/privacidade", escolha="nao", pagina="/promocoes", marca="Rayhaan")
    assert result.location == "/promocoes?marca=Rayhaan"
    assert (
        post("/privacidade", escolha="nao", pagina="//outro.invalid").status_code == 400
    )
    assert con.execute("SELECT count(*) FROM products WHERE active").fetchone()[0] == 37


def test_collections(client):
    get, _, _, con = client

    def ids(path):
        return [int(x) for x in re.findall(r'id="item-([0-9]+)"', get(path).text)]

    newest = con.execute(
        "SELECT id FROM products WHERE active ORDER BY id DESC LIMIT 10"
    ).fetchall()
    promos = con.execute(
        "SELECT id FROM products WHERE active AND discount>0"
    ).fetchall()
    assert ids("/lancamentos") == [x[0] for x in newest]
    assert set(ids("/promocoes")) == {x[0] for x in promos}
    assert ids("/lancamentos?q=Obsidian") == []
    assert ids("/promocoes?q=Obsidian") == [2]
    assert ids("/promocoes?q=Sitar") == []
    assert set(ids("/lancamentos?ordem=asc")) == {x[0] for x in newest}
    assert ids("/lancamentos?promo=1") == [x[0] for x in newest if x in promos]
    assert 'action="/lancamentos"' in get("/lancamentos?ordem=desc").text


def test_catalogue_cart_and_checkout(client):
    get, post, _, _ = client
    html = get("/produtos").text
    assert (
        html.count("<article ") == 37 and 'item-23"' not in html and "Obsidian" in html
    )
    assert "<script" not in html and "48h" in html
    assert get("/produtos?q=Obsidian").text.count("<article ") == 1
    assert "<script>alert" not in get("/produtos?q=<script>alert").text
    assert len(get("/api/stock").json) == 37
    assert "limite" in post("/sacola", id=23, acao="mais").location
    for _i in range(2):
        response = post("/sacola", id=2, acao="mais")
        assert "Secure" in response.headers["Set-Cookie"]
    for path in ("/", "/produtos", "/lancamentos", "/promocoes", "/sobre", "/contato"):
        assert '<span id="cartCount">2</span>' in get(path).text
    cart = get("/sacola").text
    assert "528,20" in cart and "556,00" in get("/sacola?pagamento=card").text
    revision = re.search('name="revisao" value="([a-f0-9]+)"', cart)[1]
    assert "atualizar" in post("/pedido", pagamento="pix", revisao="anterior").location
    outbound = unquote(post("/pedido", pagamento="pix", revisao=revision).location)
    assert (
        outbound.startswith("https://wa.me/")
        and "Obsidian" in outbound
        and "528,20" in outbound
    )
    post("/sacola", acao="limpar")
    assert "sacola está vazia" in get("/sacola").text


def test_admin_and_audit(client):
    get, post, login, con = client
    login()
    assert get("/admin/estoque").text.count('<details class="editor"') == 38
    p = con.execute("SELECT version FROM products WHERE id=3").fetchone()
    form = {
        "id": 3,
        "version": p[0],
        "price": "375.00",
        "discount": 0,
        "discount_scope": "cash_pix",
        "name": "Sitar",
        "brand": "Mawwal",
        "stock": 4,
        "family": "Floral frutado",
        "active": 1,
        "notes": "Teste local",
    }
    assert post("/admin/estoque", **form).status_code == 303
    assert post("/admin/estoque", **form).status_code == 409
    assert con.execute("SELECT version,stock FROM products WHERE id=3").fetchone() == (
        p[0] + 1,
        4,
    )
    assert (
        con.execute(
            "SELECT count(*) FROM stock_movements WHERE product_id=3 AND new_stock=4"
        ).fetchone()[0]
        == 1
    )
    record = {
        "entry_date": "2026-02-08",
        "description": "Teste",
        "amount": "100.50",
        "category": "Vendas",
        "direction": "income",
        "status": "pending",
        "payment_method": "pix",
    }
    assert post("/admin/financeiro", **record).status_code == 303
    row = con.execute(
        "SELECT id,version FROM financial_entries WHERE description='Teste' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    record.update(id=row[0], version=row[1], status="paid")
    assert post("/admin/financeiro", **record).status_code == 303
    assert post("/admin/financeiro", **record).status_code == 409
    assert (
        con.execute(
            "SELECT count(*) FROM financial_entry_history WHERE entry_id=%s", (row[0],)
        ).fetchone()[0]
        == 2
    )
    assert "100,50" in get("/admin/financeiro?mes=2026-02").text
    post("/admin/sair", sair="sim")
    assert get("/admin/financeiro").status_code == 303


def test_optional_statistics(client):
    get, post, login, con = client

    def counts():
        return con.execute(
            "SELECT count(*),count(distinct visitor_hash),count(distinct session_hash) FROM itj_traffic"
        ).fetchone()

    initial = counts()
    get("/")
    assert counts() == initial
    post("/privacidade", escolha="sim")
    get("/")
    get("/produtos?q=Obsidian")
    get("/lancamentos")
    assert counts() == (initial[0] + 2, initial[1] + 1, initial[2] + 1)
    login()
    for period in ("day", "half", "month", "year"):
        report = get("/admin/estatisticas?periodo=" + period)
        assert report.status_code == 200 and "bairro" not in report.text.lower()
    csv = get("/admin/estatisticas.csv?periodo=year")
    assert "text/csv" in csv.content_type and "Visitantes únicos" in csv.text
    post("/privacidade", escolha="nao")
    assert counts() == initial


def test_tharawat(client):
    get, post, login, _ = client
    expected = {
        34: ("Eish Bikuli Fakhr", 31200),
        35: ("Risalat Min Alaliha", 33900),
        36: ("Alkuhul Alnabil", 30200),
        37: ("Fawz Alnaadi", 31200),
        38: ("Qahwat Kanila", 28900),
    }
    items = {p["id"]: p for p in get("/api/stock").json if p["brand"] == "Tharawat"}
    assert items.keys() == expected.keys()
    for path in (
        "/produtos?marca=Tharawat",
        "/lancamentos?marca=Tharawat",
        "/produtos?q=tharawat",
    ):
        html = get(path).text
        assert html.count("<article ") == 5
        assert all(f'id="item-{key}"' in html for key in items)
    assert get("/promocoes?marca=Tharawat").text.count("<article ") == 0
    for key, (name, price) in expected.items():
        item = items[key]
        assert (item["name"], item["price_cents"], item["stock"], item["discount"]) == (
            name,
            price,
            None,
            0,
        )
        assert len(item["notes"].split(";")) == 3
        assert item["image_path"] == f"/images/catalogue/{key}.webp"
        assert get(item["image_path"]).data[8:12] == b"WEBP"
        assert post("/sacola", id=key, acao="mais").status_code == 303
    for method in ("pix", "cash", "card"):
        cart = get("/sacola?pagamento=" + method).text
        assert "1.554,00" in cart
        assert all(name in cart for name, price in expected.values())
        revision = re.search('name="revisao" value="([a-f0-9]+)"', cart)[1]
        target = unquote(post("/pedido", pagamento=method, revisao=revision).location)
        assert all("Tharawat " + name in target for name, price in expected.values())
        assert "1.554,00" in target
    login()
    assert get("/admin/estoque?q=Tharawat").text.count('<details class="editor"') == 5


def test_sold_out_appearance(client):
    get, post, _, con = client
    # Um perfume com foto tradicional e outro com recorte da arte promocional.
    ids = (2, 38)
    previous = con.execute(
        "SELECT id,stock FROM products WHERE id IN (2,38)"
    ).fetchall()

    def card(path, key):
        return get(path).text.split(f'id="item-{key}">', 1)[1].split("</article>", 1)[0]

    try:
        for key in ids:
            assert post("/sacola", id=key, acao="mais").status_code == 303
        con.execute("UPDATE products SET stock=0 WHERE id IN (2,38)")
        for key, path in ((2, "/promocoes"), (38, "/lancamentos")):
            html = get(path).text
            assert f'class="product esgotado" id="item-{key}"' in html
            assert f'class="ficha esgotado" id="perfume-{key}"' in html
            assert "foto-esgotada" in card(path, key)
            assert "Esgotado" in card(path, key)
            assert "Consultar reposição" in card(path, key)
            assert 'disabled' in card(path, key)
            assert "limite" in post("/sacola", id=key, acao="mais").location
        assert get("/").text.count("foto-esgotada") == 2
        assert get("/sacola").text.count("foto-esgotada") == 2
        assert 'class="product" id="item-35"' in get("/produtos").text
        assert 'foto-esgotada' not in card("/produtos", 35)
        con.execute("UPDATE products SET stock=3 WHERE id IN (2,38)")
        for key in ids:
            assert f'class="product" id="item-{key}"' in get("/produtos").text
            assert "foto-esgotada" not in card("/produtos", key)
            assert "Disponível" in card("/produtos", key)
        assert "foto-esgotada" not in get("/").text
    finally:
        for key, quantity in previous:
            con.execute("UPDATE products SET stock=%s WHERE id=%s", (quantity, key))
