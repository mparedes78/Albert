"""Offline exchange-rate fixtures and CLI dispatch; no real HTTP requests."""
from datetime import datetime, timedelta, timezone
import http.client
import io
import json
import unittest
from unittest.mock import Mock, patch
from contextlib import redirect_stdout

from albert import main, Result
import research_agent as r

NOW = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)


def records():
    return [{"casa": key, "moneda": "USD", "compra": 1234.5,
             "venta": 1250.25, "fechaActualizacion": NOW.isoformat()}
            for key, _ in r.MARKETS]


def summary(rows):
    return r.summarize(json.dumps(rows).encode(), NOW)


class QuoteTests(unittest.TestCase):
    def test_all_markets(self):
        result = summary(records())
        self.assertEqual("SUCCESS", result.status)
        for expected in ("Oficial", "Blue", "MEP", "1.234,50", "1.250,25", "DolarApi"):
            self.assertIn(expected, result.message)

    def test_missing_market(self):
        self.assertEqual("PARTIAL", summary(records()[:-1]).status)

    def test_missing_buy(self):
        rows = records()
        rows[0]["compra"] = None
        result = summary(rows)
        self.assertEqual("PARTIAL", result.status)
        self.assertIn("compra no disponible", result.message)

    def test_stale(self):
        rows = records()
        for row in rows:
            row["fechaActualizacion"] = (NOW - timedelta(hours=25)).isoformat()
        result = summary(rows)
        self.assertEqual("PARTIAL", result.status)
        self.assertIn("más de 24 h", result.message)

    def test_future(self):
        rows = records()
        for row in rows:
            row["fechaActualizacion"] = (NOW + timedelta(seconds=1)).isoformat()
        self.assertEqual("UNAVAILABLE", summary(rows).status)

    def test_naive_timestamp(self):
        rows = records()
        rows[0]["fechaActualizacion"] = "2026-12-22T12:00:00"
        self.assertEqual("PARTIAL", summary(rows).status)

    def test_duplicate_market(self):
        rows = records()
        self.assertEqual("PARTIAL", summary(rows + [rows[0]]).status)

    def test_wrong_currency(self):
        rows = records()
        rows[1]["moneda"] = "EUR"
        self.assertEqual("PARTIAL", summary(rows).status)

    def test_invalid_prices(self):
        rows = records()
        for row in rows:
            row.update(compra="1200", venta=-12)
        self.assertEqual("UNAVAILABLE", summary(rows).status)

    def test_duplicate_key(self):
        with self.assertRaises(ValueError):
            r.summarize(b'[{"casa":"oficial","casa":"blue"}]', NOW)

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            r.summarize(b'[{"compra":NaN}]', NOW)

    def test_large_payload(self):
        with self.assertRaises(ValueError):
            r.summarize(b" " * (r.BYTE_LIMIT + 1), NOW)

    def test_wrong_shape(self):
        with self.assertRaises(ValueError):
            r.summarize(b'{}', NOW)

    @patch("research_agent.fetch", side_effect=TimeoutError())
    def test_failure_no_values(self, fetch):
        self.assertEqual("UNAVAILABLE", r.query_exchange_rates().status)
        fetch.assert_called_once_with()

    @patch("research_agent.http.client.HTTPSConnection")
    def test_fixed_endpoint(self, factory):
        conn = factory.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.getheader.return_value = "application/json; charset=utf-8"
        response.read1.side_effect = [b'[]', b'']
        self.assertEqual(b'[]', r.fetch())
        factory.assert_called_once_with(r.HOST, timeout=r.TIMEOUT)
        self.assertEqual(("GET", r.PATH), conn.request.call_args.args)
        conn.close.assert_called_once()

    @patch("research_agent.http.client.HTTPSConnection")
    def test_redirect_refused(self, factory):
        conn = factory.return_value
        conn.getresponse.return_value.status = 302
        with self.assertRaises(ValueError):
            r.fetch()
        conn.close.assert_called_once()

    @patch("research_agent.http.client.HTTPSConnection")
    def test_fetch_cap(self, factory):
        conn = factory.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.getheader.return_value = "application/json"
        response.read1.side_effect = lambda n: b'x' * n
        with self.assertRaises(ValueError):
            r.fetch()
        conn.close.assert_called_once()

    @patch("research_agent.query_exchange_rates", return_value=Result("SUCCESS", "fixture"))
    def test_cli_dispatch(self, agent):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0, main(["Albert, buscame la cotización del dólar"]))
        self.assertIn("Consultando", output.getvalue())
        self.assertIn("fixture", output.getvalue())
        agent.assert_called_once_with()

    @patch("research_agent.query_exchange_rates")
    def test_no_network_for_other_intent(self, agent):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(2, main(["Albert, hola"]))
        agent.assert_not_called()
