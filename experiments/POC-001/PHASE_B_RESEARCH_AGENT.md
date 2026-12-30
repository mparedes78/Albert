# POC-001-B — Research Agent

## Objective and hypothesis
A read-only, authorized exchange-rate intent can retrieve and validate
external source data without passing the user's free text to the provider.

## Requirements and architecture
Reuse Python's standard library; one fixed HTTPS GET to
https://dolarapi.com/v1/dolares, without redirect following or credentials.
The provider is a third-party aggregator (DolarHoy and Ámbito Financiero),
not an official central-bank feed. The documented array contains market,
currency, buy/sell and update timestamp. Select only oficial, blue and
bolsa (MEP); display ARS per USD and the source timestamp, in Argentina
time when timezone data is available, otherwise UTC.

Source documentation:
- https://dolarapi.com/docs/argentina/operations/get-dolares
- https://dolarapi.com/docs/argentina/operations/get-dolar-bolsa

Client validates payload size, JSON structure, duplicate records/keys,
positive finite numeric prices (sanity ceiling ARS 1 billion), currency,
timezone-aware timestamp and future timestamps. Missing or invalid prices,
markets and timestamps are explicit; no historical cache or synthetic
fallback. A quote older than 24 hours is labeled as the last publication,
not current. This 24-hour policy is a conservative POC choice, not a market
freshness standard; weekends may legitimately produce older quotes.
Prices are displayed to two decimal places. No transactions or recommendations.

## Implementation and resource limits
Text -> existing deterministic router -> Research Agent -> fixed HTTPS
provider -> validation -> Spanish response. No external call on import,
unknown intent or hardware intent. At most 64 KiB accumulated response and
5-second socket timeout, with elapsed-time checks between reads. DNS,
connection setup and individual blocking operations do not have a proven
hard overall deadline. No background service or extra dependencies.
Actual memory/latency on MAXIOMEN remain unmeasured. Network requests reveal
normal connection metadata to the provider; no personal command text, local
hardware data, tokens or credentials are sent.

## Tests and acceptance
19 new offline fixture tests (36 POC tests total passed locally).
They cover all markets, partial data, age, future and naive timestamps,
duplicate records/JSON keys, wrong currency, invalid/nonfinite values,
response bounds, fixed endpoint, redirect rejection, network failure,
CLI routing and no network on unknown intent.
Run in the target directory:

```bash
python3 -B -m unittest -q
python3 -B albert.py "Albert, buscame la cotización del dólar"
```

Target success requires actual provider data with the named markets and
source timestamps, or an explicit partial/unavailable response for invalid
or unavailable data. A partial/unavailable response validates failure
handling but is not a successful complete live quote. Real target network
smoke, timing and resource measurements are PENDING.

## Limitations and next step
No live network test in the development sandbox. No LLM intent classifier,
voice, browser control, actual media playback or distributed operation.
No changes to EXP-002 formal acceptance. After target validation, review
an authorized named playlist URL and implement the media adapter without
claiming playback until it can be verified.
