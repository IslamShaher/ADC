# Hypermarket app: product design

This document explains the design decisions behind the prototype in this
folder. It covers how in-store purchases get saved, how to get customers to
install the app, how leading grocery apps are organised, and how deli and
butcher ordering and payment work.

Research is current to December 2026, from search summaries of official and
trade sources (listed at the end). Items marked *unverified* need checking
before you rely on them.

---

## 1. Capturing in-store purchases under the customer's phone number

The goal: everything a customer buys at the till is saved under their mobile
number, so the app can suggest "Buy again" and pre-fill the next order.

### The options, best first

| # | Method | How it works | Accuracy | Store work needed | Fraud risk |
|---|---|---|---|---|---|
| 1 | **POS integration: phone number or member QR at the till** | Cashier types the customer's number, or scans the QR in the app. The POS sends the itemised basket to our server. | Exact (barcode, quantity, price) | POS change + server API | None |
| 2 | **QR printed on the receipt** | POS prints a signed QR (`HMR1|store|receipt|time|total|sig`). It has already uploaded the basket; the customer scans the QR to claim it. | Exact | Small POS change (print a QR, upload baskets) | Low: signed, claimable once |
| 3 | **Tax-authority e-receipt QR** (Egypt ETA, Saudi ZATCA) | Customer scans the QR the law already requires. The server matches it to the retailer's own POS record (by receipt UUID, or store + time + total). | Exact, when matched | None at the till | Low |
| 4 | **Photo of the paper receipt (OCR)** | Phone reads the text (Google ML Kit), the app parses lines and matches them to the catalog, the customer confirms. | ~85–95%, needs review | None | Medium: needs duplicate and edit checks |
| 5 | Loyalty/ERP batch export | Nightly export of transactions with a loyalty ID. | Exact, but a day late | Data export job | None |

Card-linked data from banks is **not** an option: it gives the merchant and
total, never the items.

### Recommendation

**Build 1 and 2 first, keep 4 as a fallback, and use 3 where it works.**

- **Phone number at the till is the key.** Lulu does exactly this with its
  Happiness programme: the cashier takes the registered mobile number, or
  the customer shows an app QR. Purchases are saved **before the customer
  ever installs the app**, so on first sign-in their history is already
  there. The prototype shows this: the demo number arrives with six months
  of purchases.
- **The member QR is generated on the phone** (HMAC of customer id and time
  slot, refreshed every 5 minutes), so it works with no internet in the
  store. A common complaint in Lidl Plus reviews is that the card won't load
  without Wi-Fi. A screenshot of the code stops working after a few minutes.
- **The receipt QR** covers tills that can't attach a customer mid-sale: the
  customer claims the basket afterwards in one scan.
- **Egypt ETA e-receipts:** B2C e-receipts are mandatory in phases, and each
  printed receipt carries a QR and UUID linking to the ETA portal. *Unverified:*
  whether the public portal shows item lines to anyone who scans it. Until
  that is tested with real receipts, the app sends the UUID to our server,
  which looks up the retailer's own record.
- **Saudi ZATCA QR** holds only the seller, VAT number, time, total and VAT,
  with **no items**. It proves a receipt is genuine and helps match it, nothing
  more.
- **UAE:** B2C e-invoicing is excluded so far (B2B starts January 2027).
- **OCR fallback:** Fetch handles about 80 million receipts a week with in-house
  models and still runs a fraud team. For our own stores, cross-check every
  photo against POS data (store, time, total, receipt number) instead of
  trusting OCR alone. MAF SHARE allows receipt claims for 14 days.

### What the POS integration needs

Supermarket POS platforms in the region include LS Central (Spinneys Egypt,
Shaklan Dubai, Alrimaya KSA), Odoo POS (with an Egypt ETA module), Retail
Pro, BIM POS, and ETA-approved vendors such as Daftra. Each needs:

1. A "customer" field at the start of the sale: a typed phone number or a
   scanned `HM1.` member code.
2. On sale completion, a call to `POST /pos/transactions` (see
   [API.md](API.md)) with the lines: barcode, quantity, price and total.
3. Optionally, a QR printed on the receipt (`HMR1|…`) for later claiming.

If the POS can't call out in real time, a batch upload every few minutes
works too. The customer sees the receipt a little later.

---

## 2. Getting customers to install and use the app

What has worked for others:

| Tactic | Example | Why it works |
|---|---|---|
| **Member prices only with the app or card** | Tesco Clubcard Prices, Lidl Plus, Target Circle | The strongest lever. Tesco: Clubcard covers 84% of UK sales, 18m app users, 63% of Clubcard transactions scanned digitally (FY24/25). Lidl Plus: 120m+ users in 32 countries. |
| **"Your purchases are already here"** | Lulu, Walmart, Kroger | Saving purchases by phone number before install makes first sign-in useful straight away. |
| **Skip the butcher and deli queue** | Publix order-ahead, ShopRite Order Express | A real time saving at the busiest counters, especially at Ramadan and Eid. |
| **Digital receipts** | Lidl Plus, Kroger, Lulu Oman | Returns and warranties without paper. |
| **SMS after a phone-number sale** | (synthesis) | "Your 23 items from today are saved. Open the app to reorder: link". Turns a till interaction into an install. |
| **First-scan bonus** | Common | Points or a discount the first time the member QR is scanned. |
| **Cashier prompt + QR at counters and shelves** | Common | Staff incentive per sign-up. |

Design rules that follow, all in the prototype:

- The phone number is the account. No email, no password, OTP only.
- The member QR is one tap from every screen (header icon) and works offline.
- The home "Buy again" banner changes with the customer's stage: signed out
  invites them to sign in; no history explains how to start; with history it
  offers the usual basket.

---

## 3. How leading grocery apps are organised

**Observed patterns:**

- **Instacart:** "Buy it again" link in the store header, and a home carousel
  once the customer has 6+ purchases.
- **Baymard research:** a "Buy it again" or "Order again" section filling most
  of the first home screen was easy for users to find. Checkout and
  substitutions are where grocery apps do worst.
- **Walmart:** "Easy Reorder" draws on **in-store and online** purchase history,
  sorted by frequency. Walmart Pay works by scanning the QR on the register
  from the app.
- **Kroger:** one Kroger Pay scan applies the loyalty card, coupons and payment.
  "My Purchases" shows in-store and online orders.
- **MAF Carrefour:** pushes 15–60 minute delivery. Loyalty is in the separate
  SHARE app. Reviews complain that rebuying usual items is hard, which is a
  gap to beat.
- **Breadfast (Egypt):** "Now" and "Tomorrow" modes, its own bakery, no
  butcher.

**Common home layout, top to bottom:** store or address selector and mode
toggle → search → **Buy again** → promo banners → category grid → deal rails.
Product cards show the image, price, old price on offer, and an Add button
that turns into a −/+ stepper (with "approx." for weighed items).

**Tabs in this app:**

1. **Home:** store selector, search, Buy again banner, counter promo,
   categories, offers.
2. **Categories:** grid, then product list, then product detail.
3. **Butcher** (deli and butcher counters).
4. **My items:** Buy again list and receipts, plus "Add a purchase".
5. **Account:** member QR, notifications, counter orders, language.

The cart sits in the header and in a bar at the bottom of shopping screens.
The member QR is in the home header.

Checkout runs: fulfilment (in-store pickup, curbside or delivery) → time
slot → substitution preference → payment → place order.

---

## 4. Deli and butcher ordering

**Customer flow:**

1. Choose an item, then the weight and options: fat %, grind, spices and
   packing for mince; slice thickness for deli; plus a note.
2. Choose when to prepare it:
   - **As soon as possible**;
   - **At a time I choose**;
   - **Start when I arrive**: the order waits until the customer taps "I'm
     here" or scans the QR at the entrance, so meat is cut fresh while they
     shop and nothing sits uncollected.
3. Pay in the app (see below), and get a 4-character pickup code.
4. Track the status: Paid and sent → Accepted → Cutting and weighing → Ready → Collected.
5. **"Ready" notification**, triggered by staff after weighing, never by a
   timer. Reviews of other order-ahead apps complain that timer-based
   "ready" messages arrive before the order is ready.

**Staff flow** (counter tablet; the prototype has a demo screen under
Account): incoming orders → Accept → Start → enter the weights from the
scale → Ready (charges the card and notifies the customer) → Handed over.

### Paying for items sold by weight

Staff never cut the exact weight, so the price is only known after weighing.

| Payment method | What happens | Why |
|---|---|---|
| Visa / Mastercard | **Hold** estimate + 15%, **capture** the weighed amount, release the rest | Supported by Geidea (with multiple captures), HyperPay, Paymob, PayTabs and Checkout.com |
| Meeza (Egypt), mada (KSA) | **Charge** the estimate, refund or charge the difference after weighing | Checkout.com documents that mada can't be pre-authorised |
| InstaPay / mobile wallets | Same as meeza | Push payments can't be held (*inferred*) |
| Cash at the counter | Nothing charged in the app; pay the weighed price at pickup | No-show risk; consider a deposit for big orders |

Instacart holds about 4% above the estimate and Sprouts about 15%. Choose
per category; 15% is the prototype's default.

### Notifications

- Firebase Cloud Messaging (`firebase_messaging`) as standard.
- **Huawei Push Kit** (`huawei_push`) for Huawei phones without Google
  services, which are common in Egypt and the Gulf.
- SMS or WhatsApp fallback for the "ready" message.

---

## 5. What the prototype does and doesn't do

**Done (runs on Android, iOS and web; English and Arabic with right-to-left):**

- Phone + OTP sign-in. Demo number `01001234567`, code `1234`.
- Purchases saved by phone number; Buy again ranking by frequency, recency
  and repurchase interval; usual-basket detection; one-tap "Add usual
  basket".
- Member QR (rotating, offline), with a demo "cashier scans this" button
  that adds a till basket.
- Receipt QR claim (signed, claimable once), ETA and ZATCA QR recognition,
  and receipt text parsing with catalog matching (English and Arabic, Arabic
  digits, barcodes, weights) and customer review.
- Catalog, search (English and Arabic), cart, checkout (in-store pickup,
  curbside, delivery, slots, substitutions, payment).
- Butcher and deli ordering with options, the three pickup modes, hold or
  charge payment by method, status tracking, staff screen and in-app ready
  notifications.

**Still mocked, so the next steps:**

1. Backend service implementing [API.md](API.md) (the `MockBackend` class
   shows the behaviour).
2. POS connector for the pilot chain's POS (LS Central / Odoo / other).
3. Payment gateway adapter behind `PaymentGateway` (Paymob or Geidea for
   Egypt; HyperPay or Checkout.com for KSA).
4. Push notifications (FCM + Huawei) and an SMS fallback.
5. Receipt photo capture: `image_picker` + `google_mlkit_text_recognition`
   feeding the existing `ReceiptParser`. The prototype takes pasted text.
6. Test the ETA QR with real receipts.
7. Product images, real catalog, store selector, addresses.
8. Move strings to ARB files (`flutter_localizations` is already set up).

---

## Sources

- Walmart Pay: https://www.walmart.com/walmartpay · Easy Reorder: https://www.retaildive.com/news/walmart-unveils-easy-reorder-of-frequent-purchases/447872
- Kroger Pay: https://www.kroger.com/svchubkrpayicon · receipts: https://www.citymarket.com/i/receipt
- Instacart Buy it again: https://docs.instacart.com/storefront/learn_about_your_storefront/shopping/buy_it_again
- Baymard grocery UX: https://baymard.com/research-articles/online-grocery-ecommerce-ux-2026
- SHARE / Carrefour: https://www.sharerewards.com/en/share-world/industry/carrefour
- Lulu Happiness: https://gulfnews.com/business/corporate-news/lulu-launches-happiness-rewards-programme-1.1679380663440
- Breadfast: https://sacra.com/c/breadfast
- Tesco FY24/25: https://www.lse.co.uk/rns/preliminary-results-202425-uf14d2lsndh961f.html
- Lidl Plus: https://retailtechinnovationhub.com/category/loyalty-and-rewards/lidl-plus-goes-global-with-us-launch-as-retailers-app-hits-120-million-users-across-32-countries
- Egypt ETA e-receipt: https://eta.gov.eg/sites/default/files/2023-09/ERECEIPT-FAQ-V22-7-9-2023.pdf · https://kpmg.com/us/en/taxnewsflash/news/2025/07/tnf-egypt-new-taxpayers-required-to-comply-with-mandate-to-issue-electronic-receipts-for-b2c-transactions.html · Odoo module: https://apps.odoo.com/apps/modules/19.0/pos_eg_eta_receipt
- ZATCA QR: https://zatca.gov.sa/en/E-Invoicing/Introduction/Guidelines/Documents/E-invoicing-Detailed-Technical-Guideline.pdf
- UAE e-invoicing: https://kpmg.com/us/en/taxnewsflash/news/2026/07/tnf-uae-phased-implementation-of-e-invoicing-beginning-january-1-2027.html
- Fetch receipts: https://business.fetch.com/trends-and-insights/fraud-prevention-receipt-processing-campaign-measurement
- LS Retail customers: https://lsretail.com/customers/spinneys · https://lsretail.com/customers/alrimaya
- Receiptable (MENA digital receipts): https://www.zawya.com/en/press-release/companies-news/receiptable-and-invo-partner-to-bring-paperless-receipts-to-8-000-merchants-across-mena-qa0pymyd
- Publix order ahead: https://www.publix.com/order · ShopRite: https://shoprite.com/deli-app-faq · FoodStorm: https://company.instacart.com/enterprise-platform/connected-stores/foodstorm
- Weight holds: https://instacart.com/help/section/360007797992 · https://sprouts.com/faqs/what-is-the-temporary-authorization-hold-on-my-card
- Geidea: https://docs.geidea.net/ · HyperPay: https://hyperpay.docs.oppwa.com/initial-payment · Checkout.com mada: https://www.checkout.com/docs/payments/add-payment-methods/mada
- Huawei push: https://pub.dev/packages/huawei_push
