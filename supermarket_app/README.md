# Hypermarket app (Flutter prototype)

A grocery app for Egypt and the Gulf with three ideas at its core:

1. **Purchases saved under the customer's phone number.** In store (member
   QR or phone number at the till, receipt QR, tax e-receipt QR, receipt
   photo) and in the app. These feed a **"Buy again"** banner at the top of
   home and a one-tap "usual basket".
2. **Deli and butcher ordering:** choose cut, weight, fat and slicing; pay in
   the app (card hold for weighed items); get notified when it's ready; or
   have it cut only when you arrive.
3. **The usual grocery app:** categories, search, cart, checkout with in-store
   pickup, curbside or delivery.

English and Arabic (full right-to-left). Runs on Android, iOS and web from
one codebase.

| Buy again | Butcher options | Pay for weighed items | Ready | Member QR | Arabic |
|---|---|---|---|---|---|
| ![](docs/screenshots/04_home_buy_again.png) | ![](docs/screenshots/06_butcher_options.png) | ![](docs/screenshots/08_counter_payment.png) | ![](docs/screenshots/10_order_ready.png) | ![](docs/screenshots/13_member_qr.png) | ![](docs/screenshots/15_home_arabic.png) |

**Read next:**

- [docs/PRODUCT_DESIGN.md](docs/PRODUCT_DESIGN.md): how purchases are
  collected (POS integration vs receipt scanning), how to get customers to
  install the app, how other grocery apps are organised, and how payment for
  weighed items works.
- [docs/API.md](docs/API.md): the server and POS integration contract.

## Run it

Needs Flutter 3.35 or newer.

```bash
flutter pub get
flutter run                       # phone or emulator
flutter run -d chrome             # web
flutter test                      # 35 tests
```

**Demo:**

- Sign in with **01001234567** and code **1234**. This number has six months
  of store purchases, so "Buy again" is full. Any other number starts empty.
- **Member QR** (top-right of home): "Demo: the cashier scans this code"
  adds a till basket.
- **My items → camera icon:** claim a sample receipt QR, or "Try a sample
  receipt" to see receipt-text parsing.
- **Butcher tab:** order mince, pay, and the demo counter accepts, weighs and
  sends "ready" within about 11 seconds. Account → Counter staff screen lets
  you do the staff part by hand (turn off "Play the staff automatically").

## Code map

```
lib/
  main.dart, app.dart        wiring, theme, 5-tab shell, in-app notification banners
  core/                      Money (piasters), theme
  models/                    Product, Purchase (+ source), CounterItem/Order, GroceryOrder, Customer
  services/
    buy_again.dart           ranking: frequency + recency + repurchase interval; usual basket
    receipt_parser.dart      OCR text -> lines (qty × price, weights, barcodes, Arabic digits)
    catalog_matcher.dart     receipt lines -> products (barcode, then fuzzy EN/AR + aliases)
    receipt_qr.dart          our signed receipt QR, Egypt ETA link, Saudi ZATCA TLV
    member_token.dart        rotating offline member QR (HMAC, 5-minute slots)
    payment.dart             hold-then-capture vs charge-then-adjust by payment method
    notifications.dart       in-app inbox (FCM / Huawei Push in production)
  data/
    backend.dart             BackendApi interface + MockBackend (in-memory server)
    seed.dart                sample catalog, counters, 6-month demo history, sample receipt
  state/                     ChangeNotifier models (provider)
  ui/                        screens
test/                        unit, flow and widget tests
```

`MockBackend` and `MockPaymentGateway` are behind interfaces. Replacing them
with HTTP and gateway implementations is the main step to production; see
the list at the end of PRODUCT_DESIGN.md.

**Note on Flutter 3.47+:** newer SDKs mark `package:flutter/material.dart`
as deprecated in favour of `package:material_ui`. The app keeps the classic
import so it still builds on older SDKs, and `analysis_options.yaml`
silences that notice.

Prices and products in the demo data are illustrative.
