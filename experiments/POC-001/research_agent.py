"""POC-001-B: bounded, read-only Argentine exchange-rate lookup."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import http.client
import json
import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from albert import Result

HOST = "dolarapi.com"
PATH = "/v1/dolares"
SOURCE = "DolarApi (dolarapi.com)"
BYTE_LIMIT = 65536
TIMEOUT = 5
MAX_AGE = timedelta(hours=24)
MARKETS = (("oficial", "Oficial"), ("blue", "Blue"), ("bolsa", "MEP"))


def fetch():
    """Fetch only the documented HTTPS endpoint; never follow redirects."""
    deadline = time.monotonic() + TIMEOUT
    conn = http.client.HTTPSConnection(HOST, timeout=TIMEOUT)
    try:
        conn.request("GET", PATH, headers={
            "Accept": "application/json", "User-Agent": "AlbertIQ-POC/0.1"})
        response = conn.getresponse()
        if response.status != 200 or response.getheader("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            raise ValueError("unexpected response")
        chunks = bytearray()
        while True:
            if time.monotonic() >= deadline:
                raise TimeoutError("quote deadline")
            chunk = response.read1(min(4096, BYTE_LIMIT + 1 - len(chunks)))
            if time.monotonic() >= deadline:
                raise TimeoutError("quote deadline")
            if not chunk:
                return bytes(chunks)
            chunks.extend(chunk)
            if len(chunks) > BYTE_LIMIT:
                raise ValueError("quote response exceeds limit")
    finally:
        conn.close()


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def reject_constant(value):
    raise ValueError("nonfinite JSON token")


def price(value):
    if not isinstance(value, Decimal) or not value.is_finite() or not (0 < value <= Decimal("1000000000")):
        return None
    return format(value, ",.2f").translate(str.maketrans(",.", ".,"))


def timestamp(value):
    if not isinstance(value, str) or len(value) > 40:
        raise ValueError("invalid timestamp")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("missing timestamp offset")
    return parsed.astimezone(timezone.utc)


def render_time(at):
    try:
        local = at.astimezone(ZoneInfo("America/Argentina/Buenos_Aires"))
        return local.strftime("%d/%m/%Y %H:%M:%S (Argentina)")
    except ZoneInfoNotFoundError:
        return at.strftime("%d/%m/%Y %H:%M:%S UTC")


def selected_markets(market):
    if market=="all":
        return MARKETS
    key={"official":"oficial","blue":"blue","mep":"bolsa"}.get(market)
    if key is None:
        raise ValueError("unsupported market")
    return tuple(row for row in MARKETS if row[0]==key)


def summarize(raw, now, market="all"):
    markets=selected_markets(market)
    if len(raw) > BYTE_LIMIT:
        raise ValueError("response exceeds limit")
    if now.tzinfo is None:
        raise ValueError("evaluation clock needs timezone")
    data = json.loads(raw, parse_float=Decimal, parse_int=Decimal,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)
    if not isinstance(data, list):
        raise ValueError("unexpected response shape")
    lines = []
    complete = usable = 0
    for key, label in markets:
        rows = [r for r in data if isinstance(r, dict) and r.get("casa") == key]
        if len(rows) != 1 or rows[0].get("moneda") != "USD":
            lines.append(f"{label}: sin cotización verificable.")
            continue
        row = rows[0]
        try:
            at = timestamp(row.get("fechaActualizacion"))
        except (ValueError, OverflowError):
            lines.append(f"{label}: fecha de actualización inválida.")
            continue
        if at > now:
            lines.append(f"{label}: fecha de actualización futura; dato descartado.")
            continue
        buy, sell = price(row.get("compra")), price(row.get("venta"))
        if buy is None and sell is None:
            lines.append(f"{label}: sin precios verificables.")
            continue
        stale = now - at > MAX_AGE
        if not stale and buy is not None and sell is not None:
            complete += 1
        usable += 1
        suffix = "; última publicación, más de 24 h de antigüedad" if stale else ""
        lines.append(f"{label}: compra {('ARS ' + buy) if buy else 'no disponible'}; "
                     f"venta {('ARS ' + sell) if sell else 'no disponible'}; "
                     f"actualización {render_time(at)}{suffix}.")
    status = "SUCCESS" if complete == len(markets) else "PARTIAL" if usable else "UNAVAILABLE"
    return Result(status, "\n" + "\n".join(lines) + f"\nFuente: {SOURCE}. Valores informativos, no garantizados.")


def query_exchange_rates(market="all"):
    try:
        selected_markets(market)
        return summarize(fetch(), datetime.now(timezone.utc),market)
    except (OSError, ValueError, http.client.HTTPException, RecursionError, OverflowError):
        return Result("UNAVAILABLE", f"No pude obtener cotizaciones verificables de {SOURCE}. No usaré valores inventados.")
