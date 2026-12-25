"""Estatísticas opcionais. O identificador do navegador e a sessão são aleatórios."""

import csv
import io
import os
import re
import uuid
from datetime import timedelta
from urllib.parse import unquote

import psycopg
from flask import Response, redirect, request

from itj.core import IS_VERCEL, all_rows, cookie, db, digest, today

PREF = "__Host-itj_stats"
VISITOR = "__Host-itj_visitor"
VISIT = "__Host-itj_session"
PERIODS = {"day": "Dia", "half": "Quinzena", "month": "Mês", "year": "Ano"}
LABELS = {
    "day": "Hoje",
    "half": "Quinzena atual",
    "month": "Mês atual",
    "year": "Ano atual",
}
GEO = {"country": "Países", "region": "Estados e regiões", "city": "Municípios"}
DEVICE = {
    "desktop": "Computador",
    "tablet": "Tablet",
    "mobile": "Celular",
    "unknown": "Outro",
}
WEEK = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]


def identifier(name):
    try:
        return str(uuid.UUID(request.cookies.get(name, ""), version=4))
    except ValueError:
        return None


def privacy(action=None, destination="/"):
    if action is None:
        return request.cookies.get(PREF)
    response = redirect(destination, 303)
    if action == "nao":
        visitor = identifier(VISITOR)
        if visitor:
            db().execute(
                "DELETE FROM itj_traffic WHERE visitor_hash=%s", (digest(visitor),)
            )
        cookie(response, VISITOR, "", 0)
        cookie(response, VISIT, "", 0)
    cookie(response, PREF, action, 31536000)
    return response


def geo(header, limit):
    if not IS_VERCEL:
        return ""
    raw = request.headers.get("X-Vercel-IP-" + header, "")
    return re.sub(r"[\x00-\x1f\x7f]", "", unquote(raw)).strip()[:limit]


def register_visit(response):
    if os.getenv("VERCEL_ENV") == "preview":
        return
    agent = request.user_agent.string
    if (
        privacy() != "sim"
        or not agent
        or re.search(
            "bot|spider|crawler|headless|preview|curl|python-requests",
            agent,
            re.IGNORECASE,
        )
    ):
        return
    if (
        "prefetch" in request.headers.get("Sec-Purpose", "")
        or request.headers.get("Purpose") == "prefetch"
    ):
        return
    user = identifier(VISITOR) or str(uuid.uuid4())
    session = identifier(VISIT) or str(uuid.uuid4())
    device = (
        "tablet"
        if re.search(r"ipad|tablet|android(?!.*mobile)", agent, re.IGNORECASE)
        else "mobile"
        if re.search(r"mobile|iphone|android", agent, re.IGNORECASE)
        else "desktop"
    )
    try:
        with db().transaction():
            db().execute(
                """INSERT INTO itj_traffic(event_id,visitor_hash,session_hash,country,region,city,device)
                SELECT %s,%s,%s,%s,%s,%s,%s WHERE (SELECT count(*) FROM itj_traffic WHERE visitor_hash=%s
                AND visited_at>=now()-interval '1 minute') < 15""",
                (
                    uuid.uuid4(),
                    digest(user),
                    digest(session),
                    geo("Country", 2).upper()[:2],
                    geo("Country-Region", 8),
                    geo("City", 120),
                    device,
                    digest(user),
                ),
            )
            db().execute("""DELETE FROM itj_traffic WHERE event_id IN (SELECT event_id FROM itj_traffic
                        WHERE visited_at<now()-interval '25 months' LIMIT 500)""")
    except psycopg.Error as exc:
        from flask import current_app

        current_app.logger.warning(
            "Falha ao registrar estatística (%s)", type(exc).__name__
        )
        return
    cookie(response, VISITOR, user, 31536000)
    cookie(response, VISIT, session, 1800)


def limits(day, period):
    start = day.replace(day=1)
    end = (start + timedelta(days=32)).replace(day=1)
    if period == "day":
        return day, day + timedelta(days=1)
    if period == "half":
        middle = start.replace(day=16)
        return (start, middle) if day.day < 16 else (middle, end)
    if period == "year":
        return day.replace(month=1, day=1), day.replace(
            year=day.year + 1, month=1, day=1
        )
    return start, end


WHERE = """ FROM itj_traffic WHERE visited_at >= (%s::date::timestamp AT TIME ZONE 'America/Sao_Paulo')
           AND visited_at < (%s::date::timestamp AT TIME ZONE 'America/Sao_Paulo') """
COUNT = "count(distinct visitor_hash) visitors, count(distinct session_hash) sessions, count(*) views"


def summary(day, period):
    start, end = limits(day, period)
    current = today()
    # Um único recorte para todas as distribuições, sem somar visitantes entre dias.
    buckets = {
        "day": "HH24:00",
        "half": "YYYY-MM-DD",
        "month": "YYYY-MM-DD",
        "year": "YYYY-MM",
    }[period]
    with db().transaction():
        db().execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        ranges = [(period, day)] + [(p, current) for p in PERIODS]
        args = [d for p, dayref in ranges for d in limits(dayref, p)]
        stats = all_rows(
            " UNION ALL ".join(f"SELECT {i} AS seq, {COUNT}" + WHERE for i in range(5))
            + " ORDER BY seq",
            args,
        )
        rows = all_rows(
            f"""WITH hits AS (SELECT visitor_hash,session_hash,visited_at AT TIME ZONE 'America/Sao_Paulo' AS local_at,
                    country,region,city,device {WHERE})
           SELECT grp.kind,grp.label,{COUNT}
           FROM hits CROSS JOIN LATERAL (VALUES
             ('trend',to_char(local_at,'{buckets}')),
             ('hours',to_char(local_at,'HH24')),
             ('week',extract(isodow FROM local_at)::int::text),
             ('device',device::text),
             ('country',coalesce(nullif(country,''),'Não informado')),
             ('region',concat_ws(' / ',coalesce(nullif(region,''),'Não informado'),nullif(country,''))),
             ('city',concat_ws(' / ',coalesce(nullif(city,''),'Não informado'),nullif(region,''),nullif(country,'')))
             ) AS grp(kind,label) GROUP BY 1,2 ORDER BY 1,3 DESC,2""",
            (start, end),
        )
    groups = {k: [] for k in ("trend", "hours", "week", "device", *GEO)}
    for r in rows:
        groups[r["kind"]].append(r)
    groups["trend"].sort(key=lambda x: x["label"])
    for r in groups["trend"]:
        r["label"] = "/".join(reversed(r["label"].split("-")))
    for group, labels in [
        ("hours", {f"{i:02d}": f"{i:02d}h" for i in range(24)}),
        ("week", {str(i + 1): v for i, v in enumerate(WEEK)}),
    ]:
        index = {r["label"]: r for r in groups[group]}
        groups[group] = [
            dict(index.get(k, {"visitors": 0, "sessions": 0, "views": 0}), label=text)
            for k, text in labels.items()
        ]
    for r in groups["device"]:
        r["label"] = DEVICE.get(r["label"], "Outro")
    peak = max(r["views"] for r in groups["hours"])
    peak_times = (
        ", ".join(r["label"] for r in groups["hours"] if r["views"] == peak)
        if peak
        else ""
    )
    return {
        "start": start,
        "last": end - timedelta(days=1),
        "period": period,
        "day": day,
        "periods": PERIODS,
        "quick": list(zip(LABELS.values(), stats[1:])),
        "total": stats[0],
        "groups": groups,
        "geo": GEO,
        "peak": peak,
        "peak_times": peak_times,
    }


def csv_file(data):
    target = io.StringIO(newline="")
    w = csv.writer(target, delimiter=";", quoting=csv.QUOTE_ALL)

    def line(kind, label, r):
        clean = str(label)
        if clean.lstrip().startswith(("=", "+", "-", "@")):
            clean = "'" + clean
        w.writerow((kind, clean, r["visitors"], r["sessions"], r["views"]))

    w.writerow(("Grupo", "Descrição", "Visitantes únicos", "Sessões", "Acessos"))
    line("Total", f"{data['start']:%d/%m/%Y} a {data['last']:%d/%m/%Y}", data["total"])
    for label, r in data["quick"]:
        line("Resumo atual", label, r)
    for kind, title in {
        "trend": "Evolução",
        "hours": "Horário",
        "week": "Dia da semana",
        "device": "Dispositivo",
        **GEO,
    }.items():
        for row in data["groups"][kind]:
            line(title, row["label"], row)
    return Response(
        "\ufeff" + target.getvalue(),
        content_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="ITJ-acessos-{data["period"]}-{data["start"]}.csv"'
        },
    )
