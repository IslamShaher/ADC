import 'package:flutter/material.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../data/backend.dart';
import '../data/seed.dart' as seed;
import '../models/purchase.dart';
import '../services/buy_again.dart';
import '../services/catalog_matcher.dart';
import '../services/receipt_qr.dart';
import '../state/cart.dart';
import '../state/catalog.dart';
import '../state/purchases.dart';
import '../state/session.dart';
import 'account_screens.dart';
import 'common.dart';

class MyItemsScreen extends StatelessWidget {
  const MyItemsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final session = context.watch<SessionModel>();
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(
          title: Text(tr(context, 'My items', 'مشترياتي')),
          actions: [
            IconButton(
              tooltip: tr(context, 'Add a receipt', 'أضف فاتورة'),
              onPressed: session.signedIn
                  ? () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const AddReceiptScreen()))
                  : null,
              icon: const Icon(Icons.add_a_photo_outlined),
            ),
            const CartButton(),
          ],
          bottom: TabBar(tabs: [
            Tab(text: tr(context, 'Buy again', 'اشتري تاني')),
            Tab(text: tr(context, 'Receipts', 'الفواتير')),
          ]),
        ),
        body: !session.signedIn
            ? _SignInPrompt()
            : const TabBarView(children: [BuyAgainList(), _ReceiptsList()]),
        bottomNavigationBar: const CartBar(),
      ),
    );
  }
}

class _SignInPrompt extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.receipt_long, size: 64, color: Brand.green),
            const SizedBox(height: 12),
            Text(
              tr(context, 'Everything you buy with your number, in one place',
                  'كل اللي بتشتريه برقمك، في مكان واحد'),
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 8),
            Text(
              tr(context, 'Purchases you made at the till with your mobile number are already saved. Sign in to see them.',
                  'المشتريات اللي عملتها عند الكاشير برقم موبايلك محفوظة بالفعل. سجّل عشان تشوفها.'),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const SignInScreen())),
              child: Text(tr(context, 'Sign in with my number', 'سجّل برقمي')),
            ),
          ],
        ),
      ),
    );
  }
}

class BuyAgainScreen extends StatelessWidget {
  const BuyAgainScreen({super.key});

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text(tr(context, 'Buy again', 'اشتري تاني')), actions: const [CartButton()]),
        body: const BuyAgainList(),
        bottomNavigationBar: const CartBar(),
      );
}

class BuyAgainList extends StatelessWidget {
  const BuyAgainList({super.key});

  @override
  Widget build(BuildContext context) {
    final purchases = context.watch<PurchasesModel>();
    final ar = isArabic(context);
    if (purchases.suggestions.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(
            tr(context, 'Nothing yet. Show your member QR at the till or add a receipt.',
                'لسه مفيش. وري كود العضوية عند الكاشير أو أضف فاتورة.'),
            textAlign: TextAlign.center,
          ),
        ),
      );
    }
    final usual = purchases.usualBasket;
    return ListView(
      padding: const EdgeInsets.only(bottom: 16),
      children: [
        if (usual.isNotEmpty)
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
            child: FilledButton.icon(
              onPressed: () {
                final n = context.read<CartModel>().addAll(
                      usual.map((s) => (product: s.product, quantity: s.usualQuantity)),
                    );
                showInfo(context, ar ? 'اتضاف $n صنف للسلة' : 'Added $n items to your cart');
              },
              icon: const Icon(Icons.add_shopping_cart),
              label: Text(tr(context, 'Add my usual basket (${usual.length} items)', 'أضف سلتي المعتادة (${usual.length} صنف)')),
            ),
          ),
        for (final s in purchases.suggestions) _SuggestionTile(s),
      ],
    );
  }
}

class _SuggestionTile extends StatelessWidget {
  const _SuggestionTile(this.s);

  final BuyAgainSuggestion s;

  @override
  Widget build(BuildContext context) {
    final ar = isArabic(context);
    final days = DateTime.now().difference(s.lastBought).inDays;
    final due = s.dueInDays;
    final dueText = due == null
        ? ''
        : due <= 0
            ? tr(context, ' · due now', ' · معاده دلوقتي')
            : due == 1
                ? tr(context, ' · due tomorrow', ' · معاده بكرة')
                : tr(context, ' · due in $due days', ' · معاده بعد $due أيام');
    return ListTile(
      leading: ProductImage(s.product, size: 48),
      title: Text(s.product.name(ar)),
      subtitle: Text(tr(
        context,
        'Bought ${s.timesBought} times · last ${days == 1 ? 'yesterday' : '$days days ago'}$dueText',
        'اشتريته ${s.timesBought} مرة · آخر مرة من $days يوم$dueText',
      )),
      trailing: AddToCart(s.product, compact: true),
    );
  }
}

String sourceLabel(BuildContext context, PurchaseSource s) => switch (s) {
      PurchaseSource.posLinked => tr(context, 'Saved at the till', 'اتحفظت عند الكاشير'),
      PurchaseSource.receiptQr => tr(context, 'Receipt QR', 'كود الفاتورة'),
      PurchaseSource.receiptPhoto => tr(context, 'Receipt photo', 'صورة الفاتورة'),
      PurchaseSource.appOrder => tr(context, 'App order', 'طلب من التطبيق'),
      PurchaseSource.counterOrder => tr(context, 'Counter order', 'طلب كاونتر'),
    };

IconData sourceIcon(PurchaseSource s) => switch (s) {
      PurchaseSource.posLinked => Icons.point_of_sale,
      PurchaseSource.receiptQr => Icons.qr_code_scanner,
      PurchaseSource.receiptPhoto => Icons.photo_camera,
      PurchaseSource.appOrder => Icons.phone_iphone,
      PurchaseSource.counterOrder => Icons.set_meal,
    };

String dateLabel(DateTime d) => '${d.day}/${d.month}/${d.year}';

class _ReceiptsList extends StatelessWidget {
  const _ReceiptsList();

  @override
  Widget build(BuildContext context) {
    final purchases = context.watch<PurchasesModel>().purchases;
    if (purchases.isEmpty) {
      return Center(child: Text(tr(context, 'No receipts yet', 'مفيش فواتير لسه')));
    }
    return RefreshIndicator(
      onRefresh: context.read<PurchasesModel>().refresh,
      child: ListView(
        children: [
          for (final p in purchases)
            ListTile(
              leading: CircleAvatar(child: Icon(sourceIcon(p.source))),
              title: Text('${p.storeName} · ${dateLabel(p.date)}'),
              subtitle: Text('${sourceLabel(context, p.source)} · ${itemsLabel(context, p.itemCount)}'),
              trailing: Text(money(context, p.total)),
              onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => PurchaseDetailScreen(p))),
            ),
        ],
      ),
    );
  }
}

class PurchaseDetailScreen extends StatelessWidget {
  const PurchaseDetailScreen(this.purchase, {super.key});

  final Purchase purchase;

  @override
  Widget build(BuildContext context) {
    final catalog = context.watch<CatalogModel>();
    final ar = isArabic(context);
    final products = [
      for (final l in purchase.lines)
        if (catalog.byId[l.productId] != null) (product: catalog.byId[l.productId]!, quantity: l.quantity),
    ];
    return Scaffold(
      appBar: AppBar(title: Text('${purchase.storeName} · ${dateLabel(purchase.date)}'), actions: const [CartButton()]),
      body: ListView(
        children: [
          ListTile(
            leading: Icon(sourceIcon(purchase.source)),
            title: Text(sourceLabel(context, purchase.source)),
            trailing: Text(money(context, purchase.total), style: const TextStyle(fontWeight: FontWeight.w800)),
          ),
          const Divider(),
          for (final l in purchase.lines)
            if (catalog.byId[l.productId] case final p?)
              ListTile(
                leading: ProductImage(p, size: 40),
                title: Text(p.name(ar)),
                subtitle: Text(qtyLabel(context, p, l.quantity)),
                trailing: Text(money(context, l.lineTotal)),
              ),
        ],
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: FilledButton.icon(
            onPressed: () {
              final n = context.read<CartModel>().addAll(products);
              showInfo(context, ar ? 'اتضاف $n صنف للسلة' : 'Added $n items to your cart');
            },
            icon: const Icon(Icons.replay),
            label: Text(tr(context, 'Order this basket again', 'اطلب السلة دي تاني')),
          ),
        ),
      ),
    );
  }
}

/// The three ways a customer can add a purchase, best first.
class AddReceiptScreen extends StatelessWidget {
  const AddReceiptScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Add a purchase', 'أضف مشتريات'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _Option(
            icon: Icons.qr_code_2,
            title: tr(context, 'Next time: show your member QR at the till', 'المرة الجاية: وري كود العضوية للكاشير'),
            body: tr(context, 'Or just tell the cashier your mobile number. Every item is saved automatically.',
                'أو قول رقم موبايلك للكاشير. كل الأصناف بتتحفظ لوحدها.'),
            onTap: () => openMemberCard(context),
          ),
          _Option(
            icon: Icons.qr_code_scanner,
            title: tr(context, 'Scan the QR on your receipt', 'امسح الكود اللي على الفاتورة'),
            body: tr(context, 'Works for our receipts and Egyptian (ETA) or Saudi (ZATCA) e-receipts.',
                'بيشتغل مع فواتيرنا ومع الفواتير الإلكترونية المصرية (ETA) والسعودية (ZATCA).'),
            onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ScanReceiptQrScreen())),
          ),
          _Option(
            icon: Icons.photo_camera_outlined,
            title: tr(context, 'Photograph a paper receipt', 'صوّر فاتورة ورق'),
            body: tr(context, 'We read the items and you check them before saving. For receipts without a QR.',
                'بنقرا الأصناف وانت بتراجعها قبل الحفظ. للفواتير اللي مفيهاش كود.'),
            onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ReceiptTextScreen())),
          ),
        ],
      ),
    );
  }
}

class _Option extends StatelessWidget {
  const _Option({required this.icon, required this.title, required this.body, required this.onTap});

  final IconData icon;
  final String title;
  final String body;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Card(
        child: ListTile(
          contentPadding: const EdgeInsets.all(14),
          leading: Icon(icon, size: 36, color: Brand.green),
          title: Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
          subtitle: Padding(padding: const EdgeInsets.only(top: 4), child: Text(body)),
          onTap: onTap,
        ),
      ),
    );
  }
}

class ScanReceiptQrScreen extends StatefulWidget {
  const ScanReceiptQrScreen({super.key});

  @override
  State<ScanReceiptQrScreen> createState() => _ScanReceiptQrScreenState();
}

class _ScanReceiptQrScreenState extends State<ScanReceiptQrScreen> {
  final _ctrl = TextEditingController();
  var _busy = false;
  var _camera = false;

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  Future<void> _claim(String raw) async {
    if (_busy) return;
    setState(() => _busy = true);
    final ar = context.read<SessionModel>().arabic;
    try {
      final payload = ReceiptQrPayload.parse(raw);
      final p = await context.read<PurchasesModel>().claimQr(payload);
      if (!mounted) return;
      showInfo(context, ar ? 'اتحفظت ${p.itemCount} صنف' : 'Saved ${p.itemCount} items to your history');
      Navigator.of(context).pop();
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final backend = context.read<PurchasesModel>().backend;
    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Scan receipt QR', 'امسح كود الفاتورة'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (_camera)
            SizedBox(
              height: 280,
              child: ClipRRect(
                borderRadius: BorderRadius.circular(16),
                child: MobileScanner(
                  onDetect: (capture) {
                    final v = capture.barcodes.isEmpty ? null : capture.barcodes.first.rawValue;
                    if (v != null) {
                      setState(() => _camera = false);
                      _claim(v);
                    }
                  },
                ),
              ),
            )
          else
            OutlinedButton.icon(
              onPressed: () => setState(() => _camera = true),
              icon: const Icon(Icons.camera_alt),
              label: Text(tr(context, 'Open camera', 'افتح الكاميرا')),
            ),
          const SizedBox(height: 16),
          TextField(
            controller: _ctrl,
            minLines: 1,
            maxLines: 3,
            decoration: InputDecoration(labelText: tr(context, 'Or paste the code', 'أو الصق الكود')),
          ),
          const SizedBox(height: 12),
          FilledButton(
            onPressed: _busy ? null : () => _claim(_ctrl.text),
            child: _busy
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : Text(tr(context, 'Add receipt', 'أضف الفاتورة')),
          ),
          if (backend is MockBackend) ...[
            const SizedBox(height: 24),
            Text(tr(context, 'Demo', 'تجربة'), style: Theme.of(context).textTheme.labelLarge),
            TextButton(
              onPressed: () => setState(() => _ctrl.text = backend.demoReceiptQr),
              child: Text(tr(context, 'Use a sample store receipt QR', 'استخدم كود فاتورة تجريبي')),
            ),
            TextButton(
              onPressed: () => setState(() => _ctrl.text = ZatcaReceiptQr.encode(
                    sellerName: 'Hyper Riyadh',
                    vatNumber: '310123456700003',
                    timestampIso: DateTime.now().toUtc().toIso8601String(),
                    total: '115.00',
                    vat: '15.00',
                  )),
              child: Text(tr(context, 'Use a sample Saudi ZATCA QR', 'استخدم كود ZATCA سعودي تجريبي')),
            ),
          ],
        ],
      ),
    );
  }
}

/// Receipt photo flow. The phone's OCR (Google ML Kit text recognition on
/// Android and iOS) turns the photo into text; this screen takes that text,
/// so the parsing and matching can be tried without a camera.
class ReceiptTextScreen extends StatefulWidget {
  const ReceiptTextScreen({super.key});

  @override
  State<ReceiptTextScreen> createState() => _ReceiptTextScreenState();
}

class _ReceiptTextScreenState extends State<ReceiptTextScreen> {
  final _ctrl = TextEditingController();

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Receipt photo', 'صورة الفاتورة'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(tr(context, 'Text read from the receipt', 'النص المقروء من الفاتورة'),
              style: Theme.of(context).textTheme.titleSmall),
          const SizedBox(height: 8),
          TextField(
            controller: _ctrl,
            minLines: 8,
            maxLines: 16,
            style: const TextStyle(fontFamily: 'monospace', fontSize: 13),
            decoration: InputDecoration(
              hintText: tr(context, 'Paste receipt text, or use the sample below', 'الصق نص الفاتورة، أو استخدم المثال'),
            ),
          ),
          TextButton(
            onPressed: () => setState(() => _ctrl.text = seed.sampleReceiptText.trim()),
            child: Text(tr(context, 'Try a sample receipt', 'جرّب فاتورة تجريبية')),
          ),
          const SizedBox(height: 8),
          FilledButton(
            onPressed: () {
              final matches = context.read<PurchasesModel>().readReceiptText(_ctrl.text);
              Navigator.of(context).push(MaterialPageRoute(builder: (_) => ReceiptReviewScreen(matches: matches)));
            },
            child: Text(tr(context, 'Read items', 'اقرا الأصناف')),
          ),
        ],
      ),
    );
  }
}

/// Customer confirms or rejects each recognised line before it is saved.
class ReceiptReviewScreen extends StatefulWidget {
  const ReceiptReviewScreen({super.key, required this.matches});

  final List<ProductMatch> matches;

  @override
  State<ReceiptReviewScreen> createState() => _ReceiptReviewScreenState();
}

class _ReceiptReviewScreenState extends State<ReceiptReviewScreen> {
  late final Set<int> _keep = {
    for (var i = 0; i < widget.matches.length; i++)
      if (widget.matches[i].product != null) i,
  };
  var _busy = false;

  @override
  Widget build(BuildContext context) {
    final ar = isArabic(context);
    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Check the items', 'راجع الأصناف'))),
      body: widget.matches.isEmpty
          ? Center(child: Text(tr(context, 'No item lines found', 'مفيش أصناف اتقرت')))
          : ListView(
              children: [
                for (var i = 0; i < widget.matches.length; i++)
                  Builder(builder: (context) {
                    final m = widget.matches[i];
                    final p = m.product;
                    return CheckboxListTile(
                      value: _keep.contains(i),
                      onChanged: p == null ? null : (v) => setState(() => v! ? _keep.add(i) : _keep.remove(i)),
                      secondary: p == null ? const Icon(Icons.help_outline) : ProductImage(p, size: 40),
                      title: Text(p == null ? tr(context, 'Not recognised', 'مش معروف') : p.name(ar)),
                      subtitle: Text(
                        '${m.line.raw}\n'
                        '${p == null ? '' : m.isConfident ? tr(context, 'Good match', 'تطابق كويس') : tr(context, 'Please check', 'راجعه')}',
                      ),
                      isThreeLine: true,
                    );
                  }),
              ],
            ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: FilledButton(
            onPressed: _busy || _keep.isEmpty
                ? null
                : () async {
                    setState(() => _busy = true);
                    final nav = Navigator.of(context);
                    try {
                      final p = await context
                          .read<PurchasesModel>()
                          .saveReceiptPhoto([for (final i in _keep) widget.matches[i]]);
                      if (!context.mounted) return;
                      showInfo(context, ar ? 'اتحفظت ${p.itemCount} صنف' : 'Saved ${p.itemCount} items');
                      nav.popUntil((r) => r.isFirst);
                    } catch (e) {
                      if (context.mounted) showError(context, e);
                      setState(() => _busy = false);
                    }
                  },
            child: Text(tr(context, 'Save ${_keep.length} items', 'احفظ ${_keep.length} صنف')),
          ),
        ),
      ),
    );
  }
}
