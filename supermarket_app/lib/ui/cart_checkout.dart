import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/money.dart';
import '../models/order.dart';
import '../models/product.dart';
import '../services/payment.dart';
import '../state/cart.dart';
import '../state/orders.dart';
import '../state/session.dart';
import 'account_screens.dart';
import 'common.dart';

class CartScreen extends StatelessWidget {
  const CartScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final cart = context.watch<CartModel>();
    final ar = isArabic(context);
    final hasWeighed = cart.lines.any((l) => l.product.soldBy == SoldBy.weight);
    return Scaffold(
      appBar: AppBar(
        title: Text(tr(context, 'Cart', 'السلة')),
        actions: [
          if (!cart.isEmpty)
            TextButton(onPressed: cart.clear, child: Text(tr(context, 'Empty cart', 'فضّي السلة'))),
        ],
      ),
      body: cart.isEmpty
          ? Center(child: Text(tr(context, 'Your cart is empty', 'السلة فاضية')))
          : ListView(
              padding: const EdgeInsets.all(12),
              children: [
                for (final l in cart.lines)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: Card(
                      child: Padding(
                        padding: const EdgeInsets.all(10),
                        child: Row(
                          children: [
                            ProductImage(l.product, size: 56),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(l.product.name(ar), style: const TextStyle(fontWeight: FontWeight.w600)),
                                  Text(money(context, l.total)),
                                ],
                              ),
                            ),
                            AddToCart(l.product),
                          ],
                        ),
                      ),
                    ),
                  ),
                if (hasWeighed)
                  Padding(
                    padding: const EdgeInsets.all(8),
                    child: Text(
                      tr(context, 'Items sold by weight are estimates; you pay for the exact weight.',
                          'الأصناف اللي بالوزن سعرها تقريبي، وبتدفع حسب الوزن الفعلي.'),
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ),
              ],
            ),
      bottomNavigationBar: cart.isEmpty
          ? null
          : SafeArea(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: FilledButton(
                  onPressed: () {
                    final signedIn = context.read<SessionModel>().signedIn;
                    Navigator.of(context).push(MaterialPageRoute(
                      builder: (_) => signedIn ? const CheckoutScreen() : const SignInScreen(next: CheckoutScreen()),
                    ));
                  },
                  child: Row(
                    children: [
                      Text(tr(context, 'Checkout', 'إتمام الطلب')),
                      const Spacer(),
                      Text(money(context, cart.subtotal), style: const TextStyle(fontWeight: FontWeight.w700)),
                    ],
                  ),
                ),
              ),
            ),
    );
  }
}

class CheckoutScreen extends StatefulWidget {
  const CheckoutScreen({super.key});

  @override
  State<CheckoutScreen> createState() => _CheckoutScreenState();
}

class _CheckoutScreenState extends State<CheckoutScreen> {
  var _fulfilment = Fulfilment.storePickup;
  late final List<TimeSlot> _slots = OrdersModel.slots(DateTime.now());
  late TimeSlot _slot = _slots.first;
  var _pay = PayMethod.card;
  var _subs = SubstitutionPreference.bestMatch;
  var _busy = false;

  @override
  Widget build(BuildContext context) {
    final cart = context.watch<CartModel>();
    final ar = isArabic(context);
    final fee = OrdersModel.feeFor(_fulfilment);
    final total = cart.subtotal + fee;

    String fulfilmentLabel(Fulfilment f) => switch (f) {
          Fulfilment.storePickup => tr(context, 'Pick up inside the store', 'استلام من داخل الفرع'),
          Fulfilment.curbside => tr(context, 'Curbside: we bring it to your car', 'للعربية: بنوصله لعربيتك'),
          Fulfilment.delivery => tr(context, 'Home delivery', 'توصيل للبيت'),
        };
    String fulfilmentNote(Fulfilment f) => switch (f) {
          Fulfilment.storePickup => tr(context, 'Free · collect at the pickup desk', 'مجاناً · استلم من مكتب الاستلام'),
          Fulfilment.curbside => tr(context, '${money(context, OrdersModel.feeFor(f))} · tap "I\'m here" when you park', '${money(context, OrdersModel.feeFor(f))} · اضغط «وصلت» لما تركن'),
          Fulfilment.delivery => tr(context, '${money(context, OrdersModel.feeFor(f))} · to your address', '${money(context, OrdersModel.feeFor(f))} · لعنوانك'),
        };

    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Checkout', 'إتمام الطلب'))),
      body: ListView(
        padding: const EdgeInsets.symmetric(vertical: 8),
        children: [
          SectionTitle(tr(context, '1. How do you want it?', '١. عايز تستلم إزاي؟')),
          RadioGroup<Fulfilment>(
            groupValue: _fulfilment,
            onChanged: (v) => setState(() => _fulfilment = v!),
            child: Column(
              children: [
                for (final f in Fulfilment.values)
                  RadioListTile<Fulfilment>(value: f, title: Text(fulfilmentLabel(f)), subtitle: Text(fulfilmentNote(f))),
              ],
            ),
          ),
          SectionTitle(tr(context, '2. Choose a time', '٢. اختار الميعاد')),
          SizedBox(
            height: 64,
            child: ListView.separated(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              scrollDirection: Axis.horizontal,
              itemCount: _slots.length,
              separatorBuilder: (_, __) => const SizedBox(width: 8),
              itemBuilder: (_, i) {
                final s = _slots[i];
                final today = s.start.day == DateTime.now().day;
                return ChoiceChip(
                  selected: s == _slot,
                  onSelected: (_) => setState(() => _slot = s),
                  label: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(today ? tr(context, 'Today', 'النهارده') : tr(context, 'Tomorrow', 'بكرة'),
                          style: const TextStyle(fontSize: 11)),
                      Text(s.label(), style: const TextStyle(fontWeight: FontWeight.w700)),
                    ],
                  ),
                );
              },
            ),
          ),
          SectionTitle(tr(context, '3. If an item is out of stock', '٣. لو صنف مش موجود')),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: SegmentedButton<SubstitutionPreference>(
              segments: [
                ButtonSegment(value: SubstitutionPreference.bestMatch, label: Text(tr(context, 'Best match', 'أقرب بديل'))),
                ButtonSegment(value: SubstitutionPreference.callMe, label: Text(tr(context, 'Call me', 'كلّمني'))),
                ButtonSegment(value: SubstitutionPreference.noSubstitutes, label: Text(tr(context, 'Remove it', 'شيله'))),
              ],
              selected: {_subs},
              onSelectionChanged: (v) => setState(() => _subs = v.first),
            ),
          ),
          SectionTitle(tr(context, '4. Payment', '٤. الدفع')),
          RadioGroup<PayMethod>(
            groupValue: _pay,
            onChanged: (v) => setState(() => _pay = v!),
            child: Column(
              children: [
                for (final m in PayMethod.values)
                  RadioListTile<PayMethod>(
                    value: m,
                    title: Text(m == PayMethod.cashAtCounter
                        ? tr(context, 'Cash on collection', 'كاش عند الاستلام')
                        : m.label(ar)),
                  ),
              ],
            ),
          ),
          const Divider(height: 32),
          _row(context, tr(context, 'Items', 'الأصناف'), cart.subtotal),
          _row(context, tr(context, 'Service fee', 'رسوم الخدمة'), fee),
          _row(context, tr(context, 'Total', 'الإجمالي'), total, bold: true),
        ],
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: FilledButton(
            onPressed: _busy || cart.isEmpty
                ? null
                : () async {
                    setState(() => _busy = true);
                    final nav = Navigator.of(context);
                    final order = await context.read<OrdersModel>().place(
                          fulfilment: _fulfilment,
                          slot: _slot,
                          payment: _pay,
                          substitution: _subs,
                        );
                    nav.popUntil((r) => r.isFirst);
                    nav.push(MaterialPageRoute(builder: (_) => OrderPlacedScreen(order: order)));
                  },
            child: _busy
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : Text(tr(context, 'Place order · ${money(context, total)}', 'اطلب · ${money(context, total)}')),
          ),
        ),
      ),
    );
  }

  Widget _row(BuildContext context, String label, Money value, {bool bold = false}) {
    final style = TextStyle(fontWeight: bold ? FontWeight.w800 : FontWeight.normal, fontSize: bold ? 18 : 15);
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      child: Row(children: [Text(label, style: style), const Spacer(), Text(money(context, value), style: style)]),
    );
  }
}

class OrderPlacedScreen extends StatelessWidget {
  const OrderPlacedScreen({super.key, required this.order});

  final GroceryOrder order;

  @override
  Widget build(BuildContext context) {
    final where = switch (order.fulfilment) {
      Fulfilment.storePickup => tr(context, 'at the pickup desk', 'من مكتب الاستلام'),
      Fulfilment.curbside => tr(context, 'at the curbside bays', 'من أماكن الركن المخصصة'),
      Fulfilment.delivery => tr(context, 'at your door', 'على باب البيت'),
    };
    return Scaffold(
      appBar: AppBar(),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.check_circle, size: 80, color: Colors.green),
              const SizedBox(height: 16),
              Text(tr(context, 'Order ${order.id} placed', 'الطلب ${order.id} اتسجل'),
                  style: Theme.of(context).textTheme.headlineSmall),
              const SizedBox(height: 8),
              Text(
                tr(context, '${order.lines.length} items, ${order.slot.label()} $where.',
                    '${order.lines.length} صنف، ${order.slot.label()} $where.'),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 8),
              Text(
                tr(context, 'These items are now part of your Buy again list.', 'الأصناف دي اتضافت لقائمة «اشتري تاني».'),
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.bodySmall,
              ),
              const SizedBox(height: 24),
              FilledButton(
                onPressed: () => Navigator.of(context).pop(),
                child: Text(tr(context, 'Back to shopping', 'كمّل تسوق')),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
