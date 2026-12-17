import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../models/counter.dart';
import '../services/buy_again.dart';
import '../state/cart.dart';
import '../state/catalog.dart';
import '../state/counter.dart';
import '../state/purchases.dart';
import '../state/session.dart';
import 'account_screens.dart';
import 'catalog_screens.dart';
import 'common.dart';
import 'counter_screens.dart';
import 'my_items_screens.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key, required this.openTab});

  /// Switches the bottom navigation tab (2 = Deli & Butcher, 3 = My items).
  final void Function(int index) openTab;

  @override
  Widget build(BuildContext context) {
    final catalog = context.watch<CatalogModel>();
    final active = context.watch<CounterModel>().active;
    return Scaffold(
      appBar: AppBar(
        titleSpacing: 16,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(tr(context, 'Pickup from', 'استلام من'), style: Theme.of(context).textTheme.labelMedium),
            Row(
              children: [
                Flexible(
                  child: Text(tr(context, 'Hyper New Cairo', 'هايبر التجمع'),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 18)),
                ),
                const Icon(Icons.keyboard_arrow_down),
              ],
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: tr(context, 'My member QR', 'كود العضوية'),
            onPressed: () => openMemberCard(context),
            icon: const Icon(Icons.qr_code_2),
          ),
          const CartButton(),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.only(bottom: 24),
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
            child: TextField(
              readOnly: true,
              onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const SearchScreen())),
              decoration: InputDecoration(
                prefixIcon: const Icon(Icons.search),
                hintText: tr(context, 'Search 30,000 products', 'ابحث في ٣٠ ألف منتج'),
              ),
            ),
          ),
          const BuyAgainBanner(),
          if (active.isNotEmpty) ...[
            const SizedBox(height: 12),
            for (final o in active.take(2)) ActiveCounterOrderCard(order: o),
          ],
          const SizedBox(height: 12),
          _CounterPromo(onOpen: () => openTab(2)),
          SectionTitle(tr(context, 'Shop by category', 'تسوّق حسب القسم')),
          SizedBox(
            height: 108,
            child: ListView.separated(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              scrollDirection: Axis.horizontal,
              itemCount: catalog.categories.length,
              separatorBuilder: (_, __) => const SizedBox(width: 10),
              itemBuilder: (context, i) {
                final c = catalog.categories[i];
                return InkWell(
                  borderRadius: BorderRadius.circular(14),
                  onTap: () => Navigator.of(context)
                      .push(MaterialPageRoute(builder: (_) => ProductListScreen(category: c))),
                  child: SizedBox(
                    width: 84,
                    child: Column(
                      children: [
                        Container(
                          width: 64,
                          height: 64,
                          decoration: BoxDecoration(color: Color(c.colorValue), borderRadius: BorderRadius.circular(16)),
                          child: Icon(categoryIcon(c.id), color: Colors.black87),
                        ),
                        const SizedBox(height: 6),
                        Text(c.name(isArabic(context)),
                            maxLines: 2, textAlign: TextAlign.center, style: Theme.of(context).textTheme.labelMedium),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
          SectionTitle(tr(context, 'Offers this week', 'عروض الأسبوع')),
          SizedBox(
            height: 250,
            child: ListView.separated(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              scrollDirection: Axis.horizontal,
              itemCount: catalog.offers.length,
              separatorBuilder: (_, __) => const SizedBox(width: 10),
              itemBuilder: (_, i) => SizedBox(width: 160, child: ProductCard(catalog.offers[i])),
            ),
          ),
        ],
      ),
      bottomNavigationBar: const CartBar(),
    );
  }
}

/// The "Buy again" banner at the top of home. Its content depends on where
/// the customer is in the journey:
///  * signed out: invite them to sign in with the number they give at the till;
///  * signed in, no history: explain how purchases get saved;
///  * history: the usual basket that is due, one tap to add it all.
class BuyAgainBanner extends StatelessWidget {
  const BuyAgainBanner({super.key});

  @override
  Widget build(BuildContext context) {
    final session = context.watch<SessionModel>();
    final purchases = context.watch<PurchasesModel>();

    if (!session.signedIn) {
      return _BannerShell(
        title: tr(context, 'Your store purchases are waiting', 'مشترياتك من الفرع مستنياك'),
        body: tr(
          context,
          'Sign in with the mobile number you give the cashier and we will fill your cart with what you usually buy.',
          'سجّل برقم الموبايل اللي بتديه للكاشير، وهنملالك السلة باللي بتشتريه عادةً.',
        ),
        action: FilledButton.tonal(
          onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const SignInScreen())),
          child: Text(tr(context, 'Sign in with my number', 'سجّل برقمي')),
        ),
      );
    }
    if (purchases.loading && purchases.suggestions.isEmpty) {
      return const _BannerShell(title: '…', body: '', action: LinearProgressIndicator());
    }
    if (purchases.suggestions.isEmpty) {
      return _BannerShell(
        title: tr(context, 'Buy again starts at the till', '«اشتري تاني» بتبدأ من الكاشير'),
        body: tr(
          context,
          'Show your member QR when you pay, or scan the code on your receipt. Your items appear here.',
          'وري كود العضوية وانت بتدفع، أو امسح الكود اللي على الفاتورة، وهتلاقي أصنافك هنا.',
        ),
        action: FilledButton.tonal(
          onPressed: () => openMemberCard(context),
          child: Text(tr(context, 'Show my member QR', 'اعرض كود العضوية')),
        ),
      );
    }

    final usual = purchases.usualBasket;
    final top = purchases.suggestions.take(10).toList();
    final ar = session.arabic;
    final dueLine = usual.isEmpty
        ? tr(context, 'Your most bought items, one tap away.', 'أكتر حاجات بتشتريها، بضغطة واحدة.')
        : tr(context, '${itemsLabel(context, usual.length)} you usually buy are due this week.',
            '${itemsLabel(context, usual.length)} بتشتريها عادةً معادها الأسبوع ده.');
    return _BannerShell(
      title: tr(context, 'Buy again', 'اشتري تاني'),
      body: dueLine,
      action: Wrap(
        spacing: 8,
        runSpacing: 4,
        children: [
          FilledButton.icon(
            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: Brand.greenDark),
            onPressed: () {
              final items = (usual.isEmpty ? top : usual)
                  .map((s) => (product: s.product, quantity: s.usualQuantity));
              final added = context.read<CartModel>().addAll(items);
              showInfo(context, ar ? 'اتضاف $added صنف للسلة' : 'Added $added items to your cart');
            },
            icon: const Icon(Icons.add_shopping_cart),
            label: Text(usual.isEmpty
                ? tr(context, 'Add all', 'أضف الكل')
                : tr(context, 'Add usual basket', 'أضف سلتي المعتادة')),
          ),
          TextButton(
            style: TextButton.styleFrom(foregroundColor: Colors.white),
            onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const BuyAgainScreen())),
            child: Text(tr(context, 'See all', 'عرض الكل')),
          ),
        ],
      ),
      rail: SizedBox(
        height: 132,
        child: ListView.separated(
          padding: const EdgeInsets.symmetric(horizontal: 14),
          scrollDirection: Axis.horizontal,
          itemCount: top.length,
          separatorBuilder: (_, __) => const SizedBox(width: 8),
          itemBuilder: (_, i) => _BuyAgainChip(top[i]),
        ),
      ),
    );
  }
}

class _BannerShell extends StatelessWidget {
  const _BannerShell({required this.title, required this.body, required this.action, this.rail});

  final String title;
  final String body;
  final Widget action;
  final Widget? rail;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: Container(
        decoration: BoxDecoration(
          gradient: const LinearGradient(colors: [Brand.green, Brand.greenDark]),
          borderRadius: BorderRadius.circular(18),
        ),
        padding: const EdgeInsets.symmetric(vertical: 16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.replay_circle_filled, color: Colors.white),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(title,
                            style: Theme.of(context)
                                .textTheme
                                .titleLarge!
                                .copyWith(color: Colors.white, fontWeight: FontWeight.w800)),
                      ),
                    ],
                  ),
                  if (body.isNotEmpty) ...[
                    const SizedBox(height: 6),
                    Text(body, style: const TextStyle(color: Colors.white)),
                  ],
                ],
              ),
            ),
            if (rail != null) ...[const SizedBox(height: 12), rail!],
            const SizedBox(height: 12),
            Padding(padding: const EdgeInsets.symmetric(horizontal: 16), child: action),
          ],
        ),
      ),
    );
  }
}

class _BuyAgainChip extends StatelessWidget {
  const _BuyAgainChip(this.s);

  final BuyAgainSuggestion s;

  @override
  Widget build(BuildContext context) {
    final cart = context.watch<CartModel>();
    final inCart = cart.quantityOf(s.product.id) > 0;
    final due = s.dueInDays;
    String? badge;
    if (due != null && due <= 0) {
      badge = tr(context, 'Due now', 'معاده دلوقتي');
    } else if (due == 1) {
      badge = tr(context, 'Tomorrow', 'بكرة');
    } else if (due != null && due <= 7) {
      badge = tr(context, 'In $due days', 'بعد $due أيام');
    }
    return Container(
      width: 104,
      padding: const EdgeInsets.all(8),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Stack(
            children: [
              ProductImage(s.product, size: 52),
              if (badge != null)
                PositionedDirectional(
                  top: 0,
                  start: 0,
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 1),
                    decoration: BoxDecoration(color: Brand.orange, borderRadius: BorderRadius.circular(6)),
                    child: Text(badge, style: const TextStyle(color: Colors.white, fontSize: 9, fontWeight: FontWeight.w700)),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 4),
          Expanded(
            child: Text(s.product.name(isArabic(context)),
                maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: Colors.black87)),
          ),
          SizedBox(
            height: 28,
            width: double.infinity,
            child: FilledButton(
              style: FilledButton.styleFrom(
                padding: EdgeInsets.zero,
                minimumSize: const Size(0, 28),
                backgroundColor: inCart ? Colors.grey.shade300 : Brand.green,
                foregroundColor: inCart ? Colors.black87 : Colors.white,
              ),
              onPressed: () => inCart ? cart.decrement(s.product) : cart.add(s.product, s.usualQuantity),
              child: Text(
                inCart
                    ? tr(context, 'Added', 'اتضاف')
                    : tr(context, 'Add ${qtyLabel(context, s.product, s.usualQuantity).replaceAll('× ', '')}',
                        'أضف ${qtyLabel(context, s.product, s.usualQuantity).replaceAll('× ', '')}'),
                style: const TextStyle(fontSize: 12),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _CounterPromo extends StatelessWidget {
  const _CounterPromo({required this.onOpen});

  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: Material(
        color: Brand.cream,
        borderRadius: BorderRadius.circular(18),
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: onOpen,
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                Container(
                  width: 56,
                  height: 56,
                  decoration: BoxDecoration(color: Brand.red, borderRadius: BorderRadius.circular(14)),
                  child: const Icon(Icons.content_cut, color: Colors.white),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(tr(context, 'Skip the butcher and deli queue', 'من غير طابور الجزارة والديلي'),
                          style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: Colors.black87)),
                      const SizedBox(height: 4),
                      Text(
                        tr(context, 'Order your cut now, pay in the app, and we notify you when it is ready.',
                            'اطلب القطعية دلوقتي وادفع من التطبيق، وهنبلغك أول ما تجهز.'),
                        style: const TextStyle(color: Colors.black87),
                      ),
                    ],
                  ),
                ),
                const Icon(Icons.chevron_right, color: Colors.black54),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class ActiveCounterOrderCard extends StatelessWidget {
  const ActiveCounterOrderCard({super.key, required this.order});

  final CounterOrder order;

  @override
  Widget build(BuildContext context) {
    final ready = order.status == CounterOrderStatus.ready;
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
      child: Card(
        color: ready ? const Color(0xFFDDF2D1) : null,
        child: ListTile(
          leading: Icon(ready ? Icons.check_circle : Icons.timelapse, color: ready ? Brand.green : Brand.orange),
          title: Text(counterStatusText(context, order)),
          subtitle: Text(tr(context, 'Order ${order.pickupCode}', 'طلب ${order.pickupCode}')),
          trailing: const Icon(Icons.chevron_right),
          onTap: () => Navigator.of(context)
              .push(MaterialPageRoute(builder: (_) => CounterOrderScreen(orderId: order.id))),
        ),
      ),
    );
  }
}
