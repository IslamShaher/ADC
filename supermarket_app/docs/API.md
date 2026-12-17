# Server API contract

The app talks to the server through `BackendApi` (`lib/data/backend.dart`).
`MockBackend` implements it in memory and is the reference for behaviour.
This is the HTTP contract a real server should provide. All bodies are
JSON, money is in **piasters** (integer), and times are ISO 8601 in UTC.

## Customer app

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/otp` | `{phone}`: send an SMS code. Egyptian mobiles: `^01[0125]\d{8}$`. |
| POST | `/auth/verify` | `{phone, code}` → `{customer: {id, phone, name}, deviceSecret, accessToken}`. The number is the account; purchases already saved under it become visible. |
| GET | `/catalog/categories` | Categories. |
| GET | `/catalog/products?updatedSince=` | Products: `id, barcode, nameEn, nameAr, categoryId, pricePiasters, wasPricePiasters?, sizeLabel, soldBy (piece/weight), aliases[]`. |
| GET | `/counters/items` | Deli and butcher items with options. |
| GET | `/me/purchases?since=` | Every purchase saved under the customer's phone, newest first: `id, storeName, date, source, totalPiasters, lines[{productId, quantity, lineTotalPiasters}]`. |
| POST | `/me/receipts/claim` | `{qr}`: our `HMR1|…` receipt QR. Verify the signature, attach the pending basket, and refuse a second claim. |
| POST | `/me/receipts/tax-claim` | `{qr}`: ETA URL/UUID or ZATCA Base64. Match to the retailer's POS record (ETA UUID, or store + timestamp ±2 min + total). |
| POST | `/me/receipts/photo` | `{lines[{productId, quantity, lineTotalPiasters, rawText}], image?}`: lines the customer confirmed. Server checks for duplicates (same store, time and total) and holds suspicious ones for review. |
| POST | `/orders` | Grocery order: `{lines, fulfilment, slotStart, slotEnd, substitution, paymentToken}`. |
| POST | `/counter-orders` | `{counter, lines[{itemId, requestedKg, selections, note}], pickupMode, pickupAt?, paymentToken, payMethod}` → order with `pickupCode`. |
| POST | `/counter-orders/{id}/check-in` | "I'm here": releases an `onArrival` order to the counter. |
| POST | `/counter-orders/{id}/cancel` | Allowed while `placed`; voids the hold or refunds. |
| POST | `/me/push-tokens` | `{platform: fcm/hms/apns, token}`. |

## POS integration (called by the store's POS, not the app)

Authenticated per store with a client certificate or a signed API key.

### `POST /pos/transactions`

```json
{
  "storeCode": "NC01",
  "receiptNo": "48213",
  "issuedAt": "2026-12-17T08:30:00Z",
  "customer": "HM1.C1000.5881234.3fa2b9c01d2e",
  "lines": [
    {"barcode": "6223001360013", "quantity": 2, "unitPricePiasters": 4200, "lineTotalPiasters": 8400},
    {"barcode": "2000001", "quantity": 1.25, "unitPricePiasters": 1800, "lineTotalPiasters": 2250}
  ],
  "totalPiasters": 10650,
  "etaUuid": "optional 64-hex ETA receipt UUID",
  "printClaimQr": true
}
```

- `customer` is a scanned member code (`HM1.`, verified against the
  customer's device secret; current or previous 5-minute slot), **or** a
  phone number typed by the cashier, **or** null.
- With a phone number and no account yet, save under the number anyway, so
  it is waiting when the customer signs up.
- With no customer, keep the basket as *pending* for 14 days so the
  receipt QR or the tax QR can claim it.
- Response: `{claimQr?: "HMR1|NC01|48213|202612170830|10650|<sig>"}` to print
  on the receipt. The signature is the first 10 hex characters of
  HMAC-SHA256 (store key) over `store|receipt|yyyyMMddHHmm|total`.

### Counter tablet

| Method | Path | Purpose |
|---|---|---|
| GET | `/counters/{counter}/orders?status=active` | Queue for the tablet (with websocket or SSE updates). |
| POST | `/counter-orders/{id}/accept` | |
| POST | `/counter-orders/{id}/start` | |
| POST | `/counter-orders/{id}/ready` | `{weights: {lineId: kg}}`: captures the weighed amount (or adjusts), prints the bag label, sends the "ready" push. |
| POST | `/counter-orders/{id}/collected` | Saves the order to the customer's purchases. |

## Payments

The app never sees card numbers: the gateway's SDK or hosted fields return
a token. The server then:

- **Card** (`holdThenCapture`): authorise estimate × 1.15, capture the
  weighed amount at `ready`, void the rest. If the weighed amount is above
  the hold, make a second charge for the difference.
- **Meeza / mada / wallet** (`chargeThenAdjust`): charge the estimate,
  refund or charge the difference at `ready`.
- **Cash** (`payAtCounter`): nothing online.
