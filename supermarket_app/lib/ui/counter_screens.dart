import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../models/counter.dart';
import '../services/payment.dart';
import '../state/catalog.dart';
import '../state/counter.dart';
import '../state/session.dart';
import 'account_screens.dart';
import 'common.dart';

String counterName(BuildContext context, CounterType t) =>
    t == CounterType.butcher ? tr(context, 'Butcher', 'الجزارة') : tr(context, 'Deli', 'الديلي');

String counterStatusText(BuildContext context, CounterOrder o) {
  if (o.waitingForArrival) {
    return tr(context, 'Tap "I\'m here" when you arrive', 'اضغط «وصلت» أول ما توصل');
  }
  return switch (o.status) {
    CounterOrderStatus.placed => tr(context, 'Sent to the ${counterName(context, o.counter).toLowerCase()}', 'اتبعت لـ${counterName(context, o.counter)}'),
    CounterOrderStatus.accepted => tr(context, 'Accepted by the counter', 'الكاونتر استلم الطلب'),
    CounterOrderStatus.preparing => tr(context, 'Being cut and weighed', 'بيتقطع وبيتوزن'),
    CounterOrderStatus.ready => tr(context, 'Ready! Show code ${o.pickupCode}', 'جاهز! وريهم الكود ${o.pickupCode}'),
    CounterOrderStatus.collected => tr(context, 'Collected', 'اتستلم'),
    CounterOrderStatus.cancelled => tr(context, 'Cancelled', 'اتلغى'),
  };
}

String kgLabel(BuildContext context, double kg) {
  if (kg < 1) return tr(context, '${(kg * 1000).round()} g', '${(kg * 1000).round()} جم');
  final s = kg == kg.roundToDouble() ? kg.toStringAsFixed(0) : kg.toStringAsFixed(kg * 4 == (kg * 4).roundToDouble() ? 2 : 3);
  return tr(context, '$s kg', '$s كجم');
}

class CountersScreen extends StatelessWidget {
  const CountersScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(
          title: Text(tr(context, 'Deli & butcher', 'الديلي والجزارة')),
          actions: [
            IconButton(
              tooltip: tr(context, 'My counter orders', 'طلبات الكاونتر'),
              onPressed: () =>
                  Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CounterOrdersScreen())),
              icon: const Icon(Icons.receipt_long),
            ),
          ],
          bottom: TabBar(tabs: [
            Tab(icon: const Icon(Icons.set_meal), text: tr(context, 'Butcher', 'الجزارة')),
            Tab(icon: const Icon(Icons.lunch_dining), text: tr(context, 'Deli', 'الديلي')),
          ]),
        ),
        body: const TabBarView(children: [
          _CounterMenu(CounterType.butcher),
          _CounterMenu(CounterType.deli),
        ]),
      ),
    );
  }
}

class _CounterMenu extends StatelessWidget {
  const _CounterMenu(this.type);

  final CounterType type;

  @override
  Widget build(BuildContext context) {
    final items = context.watch<CatalogModel>().counter(type);
    final counter = context.watch<CounterModel>();
    final draft = counter.draft[type]!;
    final ar = isArabic(context);
    return Column(
      children: [
        Expanded(
          child: ListView(
            padding: const EdgeInsets.all(12),
            children: [
              Card(
                color: Brand.cream,
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Text(
                    type == CounterType.butcher
                        ? tr(context, 'Choose the cut, weight and fat. We start cutting when you choose, or when you arrive, and notify you when it is ready.',
                            'اختار القطعية والوزن ونسبة الدهن. بنبدأ التقطيع في الميعاد اللي تختاره أو أول ما توصل، وبنبلغك لما يجهز.')
                        : tr(context, 'Pick your cheese and cold cuts, how thin to slice them, and collect without waiting.',
                            'اختار الجبن واللانشون وسُمك التقطيع، واستلم من غير ما تستنى.'),
                    style: const TextStyle(color: Colors.black87),
                  ),
                ),
              ),
              const SizedBox(height: 8),
              for (final item in items)
                Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Card(
                    child: ListTile(
                      contentPadding: const EdgeInsets.all(10),
                      leading: Container(
                        width: 52,
                        height: 52,
                        decoration: BoxDecoration(color: Color(item.colorValue), borderRadius: BorderRadius.circular(12)),
                        child: Icon(type == CounterType.butcher ? Icons.set_meal : Icons.lunch_dining, color: Colors.white),
                      ),
                      title: Text(item.name(ar), style: const TextStyle(fontWeight: FontWeight.w600)),
                      subtitle: Text(tr(context,
                          '${money(context, item.pricePerKg)} / kg · from ${kgLabel(context, item.minKg)}',
                          '${money(context, item.pricePerKg)} / كجم · من ${kgLabel(context, item.minKg)}')),
                      trailing: FilledButton.tonal(
                        onPressed: () => showModalBottomSheet<void>(
                          context: context,
                          isScrollControlled: true,
                          showDragHandle: true,
                          builder: (_) => CounterItemSheet(item: item),
                        ),
                        child: Text(tr(context, 'Choose', 'اختار')),
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
        if (draft.isNotEmpty)
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(12, 0, 12, 8),
              child: FilledButton(
                onPressed: () => Navigator.of(context)
                    .push(MaterialPageRoute(builder: (_) => CounterCheckoutScreen(type: type))),
                child: Row(
                  children: [
                    Text(itemsLabel(context, draft.length)),
                    const Spacer(),
                    Text(tr(context, 'Review and pay', 'راجع وادفع')),
                    const SizedBox(width: 12),
                    Text('≈ ${money(context, counter.draftEstimate(type))}',
                        style: const TextStyle(fontWeight: FontWeight.w700)),
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }
}

/// Weight, options and a note for one counter item.
class CounterItemSheet extends StatefulWidget {
  const CounterItemSheet({super.key, required this.item});

  final CounterItem item;

  @override
  State<CounterItemSheet> createState() => _CounterItemSheetState();
}

class _CounterItemSheetState extends State<CounterItemSheet> {
  late double _kg = widget.item.minKg < 0.5 && widget.item.counter == CounterType.deli ? 0.25 : widget.item.minKg;
  late final Map<String, int> _sel = {for (final o in widget.item.options) o.id: 0};
  final _note = TextEditingController();

  @override
  void dispose() {
    _note.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final item = widget.item;
    final ar = isArabic(context);
    final price = item.pricePerKg * _kg;
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(item.name(ar), style: Theme.of(context).textTheme.headlineSmall!.copyWith(fontWeight: FontWeight.w700)),
              Text(tr(context, '${money(context, item.pricePerKg)} per kg', '${money(context, item.pricePerKg)} للكيلو')),
              const SizedBox(height: 16),
              Text(tr(context, 'Weight', 'الوزن'), style: const TextStyle(fontWeight: FontWeight.w700)),
              Row(
                children: [
                  IconButton.outlined(
                    tooltip: tr(context, 'Less', 'أقل'),
                    onPressed: _kg - item.stepKg >= item.minKg - 1e-9 ? () => setState(() => _kg -= item.stepKg) : null,
                    icon: const Icon(Icons.remove),
                  ),
                  Expanded(
                    child: Center(
                      child: Text(kgLabel(context, _kg),
                          style: Theme.of(context).textTheme.headlineMedium!.copyWith(fontWeight: FontWeight.w800)),
                    ),
                  ),
                  IconButton.outlined(
                    tooltip: tr(context, 'More', 'أكثر'),
                    onPressed: () => setState(() => _kg += item.stepKg),
                    icon: const Icon(Icons.add),
                  ),
                ],
              ),
              for (final o in item.options) ...[
                const SizedBox(height: 12),
                Text(o.label(ar), style: const TextStyle(fontWeight: FontWeight.w700)),
                const SizedBox(height: 6),
                Wrap(
                  spacing: 8,
                  runSpacing: 4,
                  children: [
                    for (var i = 0; i < o.choicesEn.length; i++)
                      ChoiceChip(
                        label: Text(o.choice(i, ar)),
                        selected: _sel[o.id] == i,
                        onSelected: (_) => setState(() => _sel[o.id] = i),
                      ),
                  ],
                ),
              ],
              const SizedBox(height: 12),
              TextField(
                controller: _note,
                decoration: InputDecoration(
                  labelText: tr(context, 'Note for the counter (optional)', 'ملاحظة للكاونتر (اختياري)'),
                  hintText: tr(context, 'e.g. remove the bones', 'مثلاً: شيل العضم'),
                ),
              ),
              const SizedBox(height: 16),
              FilledButton(
                style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
                onPressed: () {
                  context.read<CounterModel>().addToDraft(CounterOrderLine(
                        item: item,
                        requestedKg: _kg,
                        selections: Map.of(_sel),
                        note: _note.text,
                      ));
                  Navigator.of(context).pop();
                },
                child: Text(tr(context, 'Add · about ${money(context, price)}', 'أضف · حوالي ${money(context, price)}')),
              ),
              const SizedBox(height: 6),
              Text(
                tr(context, 'Final price depends on the exact weight cut.', 'السعر النهائي حسب الوزن الفعلي.'),
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class CounterCheckoutScreen extends StatefulWidget {
  const CounterCheckoutScreen({super.key, required this.type});

  final CounterType type;

  @override
  State<CounterCheckoutScreen> createState() => _CounterCheckoutScreenState();
}

class _CounterCheckoutScreenState extends State<CounterCheckoutScreen> {
  var _mode = PickupMode.asap;
  var _pay = PayMethod.card;
  late DateTime _at = _roundUp(DateTime.now().add(const Duration(minutes: 45)));
  var _busy = false;

  static DateTime _roundUp(DateTime d) => DateTime(d.year, d.month, d.day, d.hour, (d.minute ~/ 15 + 1) * 15);

  @override
  Widget build(BuildContext context) {
    final counter = context.watch<CounterModel>();
    final draft = counter.draft[widget.type]!;
    final ar = isArabic(context);
    final estimate = counter.draftEstimate(widget.type);
    final plan = settlementFor(_pay);
    final hold = authorizationFor(estimate);
    final ready = counter.readyEstimate(widget.type, _mode, _at);
    String hm(DateTime d) => '${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}';

    final payExplain = switch (plan) {
      SettlementPlan.holdThenCapture => tr(context,
          'We hold ${money(context, hold)} on your card and charge only the weighed price when it is ready. The rest is released.',
          'هنحجز ${money(context, hold)} على الكارت ونخصم السعر بعد الوزن بس لما يجهز، والباقي بيرجع.'),
      SettlementPlan.chargeThenAdjust => tr(context,
          'We charge ${money(context, estimate)} now and refund or charge the difference after weighing.',
          'هنخصم ${money(context, estimate)} دلوقتي ونرجّع أو نخصم الفرق بعد الوزن.'),
      SettlementPlan.payAtCounter => tr(context,
          'Pay the weighed price at the counter when you collect.', 'ادفع السعر بعد الوزن عند الكاونتر وانت بتستلم.'),
    };

    return Scaffold(
      appBar: AppBar(title: Text(tr(context, '${counterName(context, widget.type)} order', 'طلب ${counterName(context, widget.type)}'))),
      body: ListView(
        padding: const EdgeInsets.symmetric(vertical: 8),
        children: [
          for (final l in draft)
            ListTile(
              title: Text('${l.item.name(ar)} · ${kgLabel(context, l.requestedKg)}'),
              subtitle: Text(l.describe(ar)),
              trailing: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text('≈ ${money(context, l.estimatedPrice)}'),
                  IconButton(
                    tooltip: tr(context, 'Remove', 'شيل'),
                    onPressed: () => counter.removeFromDraft(widget.type, l),
                    icon: const Icon(Icons.close),
                  ),
                ],
              ),
            ),
          SectionTitle(tr(context, 'When should we prepare it?', 'نجهزه إمتى؟')),
          RadioGroup<PickupMode>(
            groupValue: _mode,
            onChanged: (v) => setState(() => _mode = v!),
            child: Column(
              children: [
                RadioListTile(
                  value: PickupMode.asap,
                  title: Text(tr(context, 'As soon as possible', 'في أسرع وقت')),
                  subtitle: Text(tr(context, 'Ready around ${hm(counter.readyEstimate(widget.type, PickupMode.asap, null))}', 'جاهز حوالي ${hm(counter.readyEstimate(widget.type, PickupMode.asap, null))}')),
                ),
                RadioListTile(
                  value: PickupMode.onArrival,
                  title: Text(tr(context, 'Start when I arrive', 'ابدأ لما أوصل')),
                  subtitle: Text(tr(context, 'Fresh cut while you shop. Tap "I\'m here" or scan the QR at the entrance.',
                      'بيتقطع طازة وانت بتتسوق. اضغط «وصلت» أو امسح الكود عند المدخل.')),
                ),
                RadioListTile(
                  value: PickupMode.scheduled,
                  title: Text(tr(context, 'At a time I choose', 'في ميعاد أختاره')),
                  subtitle: Text(hm(_at)),
                  secondary: _mode == PickupMode.scheduled
                      ? TextButton(
                          onPressed: () async {
                            final t = await showTimePicker(context: context, initialTime: TimeOfDay.fromDateTime(_at));
                            if (t != null) {
                              final now = DateTime.now();
                              setState(() => _at = DateTime(now.year, now.month, now.day, t.hour, t.minute));
                            }
                          },
                          child: Text(tr(context, 'Change', 'غيّر')),
                        )
                      : null,
                ),
              ],
            ),
          ),
          SectionTitle(tr(context, 'Pay now', 'ادفع دلوقتي')),
          RadioGroup<PayMethod>(
            groupValue: _pay,
            onChanged: (v) => setState(() => _pay = v!),
            child: Column(
              children: [
                for (final m in PayMethod.values) RadioListTile(value: m, title: Text(m.label(ar))),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Row(
                  children: [
                    const Icon(Icons.scale),
                    const SizedBox(width: 10),
                    Expanded(child: Text(payExplain)),
                  ],
                ),
              ),
            ),
          ),
          if (_mode != PickupMode.onArrival)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Text(tr(context, 'Estimated ready time: ${hm(ready)}', 'الميعاد المتوقع: ${hm(ready)}'),
                  style: Theme.of(context).textTheme.bodySmall),
            ),
        ],
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: FilledButton(
            onPressed: _busy || draft.isEmpty
                ? null
                : () async {
                    if (!context.read<SessionModel>().signedIn) {
                      await Navigator.of(context).push(MaterialPageRoute(builder: (_) => const SignInScreen()));
                      return;
                    }
                    setState(() => _busy = true);
                    final nav = Navigator.of(context);
                    final order = await counter.placeOrder(widget.type,
                        mode: _mode, method: _pay, pickupAt: _mode == PickupMode.scheduled ? _at : null);
                    nav.pushReplacement(MaterialPageRoute(builder: (_) => CounterOrderScreen(orderId: order.id)));
                  },
            child: _busy
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : Text(plan == SettlementPlan.payAtCounter
                    ? tr(context, 'Send order', 'ابعت الطلب')
                    : tr(context, 'Pay and send · ≈ ${money(context, estimate)}', 'ادفع وابعت · ≈ ${money(context, estimate)}')),
          ),
        ),
      ),
    );
  }
}

/// Live status of one counter order, the pickup code and the check-in button.
class CounterOrderScreen extends StatelessWidget {
  const CounterOrderScreen({super.key, required this.orderId});

  final String orderId;

  @override
  Widget build(BuildContext context) {
    final counter = context.watch<CounterModel>();
    final o = counter.orders.firstWhere((x) => x.id == orderId);
    final ar = isArabic(context);
    final steps = [
      (CounterOrderStatus.placed, tr(context, 'Paid and sent', 'اتدفع واتبعت')),
      (CounterOrderStatus.accepted, tr(context, 'Accepted', 'اتقبل')),
      (CounterOrderStatus.preparing, tr(context, 'Cutting and weighing', 'بيتقطع وبيتوزن')),
      (CounterOrderStatus.ready, tr(context, 'Ready to collect', 'جاهز للاستلام')),
      (CounterOrderStatus.collected, tr(context, 'Collected', 'اتستلم')),
    ];
    final current = o.status.index;
    final ready = o.status == CounterOrderStatus.ready;
    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Order ${o.pickupCode}', 'طلب ${o.pickupCode}'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: ready ? Brand.green : Brand.cream,
              borderRadius: BorderRadius.circular(18),
            ),
            child: Column(
              children: [
                Text(counterStatusText(context, o),
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: ready ? Colors.white : Colors.black87)),
                const SizedBox(height: 12),
                Text(tr(context, 'Pickup code', 'كود الاستلام'),
                    style: TextStyle(color: ready ? Colors.white70 : Colors.black54)),
                Text(o.pickupCode,
                    style: TextStyle(fontSize: 44, letterSpacing: 6, fontWeight: FontWeight.w900, color: ready ? Colors.white : Colors.black87)),
                Text(tr(context, '${counterName(context, o.counter)} counter', 'كاونتر ${counterName(context, o.counter)}'),
                    style: TextStyle(color: ready ? Colors.white : Colors.black87)),
              ],
            ),
          ),
          if (o.waitingForArrival) ...[
            const SizedBox(height: 12),
            FilledButton.icon(
              style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(56), backgroundColor: Brand.orange),
              onPressed: () => counter.checkIn(o),
              icon: const Icon(Icons.storefront),
              label: Text(tr(context, "I'm here, start my order", 'وصلت، ابدأوا طلبي')),
            ),
          ],
          const SizedBox(height: 16),
          for (final (status, label) in steps)
            ListTile(
              dense: true,
              leading: Icon(
                status.index <= current && o.status != CounterOrderStatus.cancelled
                    ? Icons.check_circle
                    : Icons.radio_button_unchecked,
                color: status.index <= current ? Brand.green : Colors.grey,
              ),
              title: Text(label, style: TextStyle(fontWeight: status.index == current ? FontWeight.w800 : FontWeight.normal)),
            ),
          const Divider(),
          for (final l in o.lines)
            ListTile(
              title: Text(l.item.name(ar)),
              subtitle: Text([
                tr(context, 'Asked ${kgLabel(context, l.requestedKg)}', 'طلبت ${kgLabel(context, l.requestedKg)}'),
                if (l.actualKg != null) tr(context, 'weighed ${kgLabel(context, l.actualKg!)}', 'الوزن ${kgLabel(context, l.actualKg!)}'),
                if (l.describe(ar).isNotEmpty) l.describe(ar),
              ].join(' · ')),
              trailing: Text(money(context, l.actualKg == null ? l.estimatedPrice : l.finalPrice)),
            ),
          ListTile(
            title: Text(o.capturedAmount == null ? tr(context, 'Estimated total', 'الإجمالي التقريبي') : tr(context, 'Final total', 'الإجمالي النهائي'),
                style: const TextStyle(fontWeight: FontWeight.w800)),
            trailing: Text(money(context, o.capturedAmount == null ? o.estimatedTotal : o.finalTotal),
                style: const TextStyle(fontWeight: FontWeight.w800)),
          ),
          if (o.authorizedAmount.piasters > 0 && o.capturedAmount == null)
            Text(tr(context, 'Held on your card: ${money(context, o.authorizedAmount)}', 'محجوز على الكارت: ${money(context, o.authorizedAmount)}'),
                style: Theme.of(context).textTheme.bodySmall),
          if (o.status == CounterOrderStatus.placed && !o.checkedIn) ...[
            const SizedBox(height: 16),
            OutlinedButton(
              onPressed: () => counter.cancel(o),
              child: Text(tr(context, 'Cancel order', 'إلغاء الطلب')),
            ),
          ],
        ],
      ),
    );
  }
}

class CounterOrdersScreen extends StatelessWidget {
  const CounterOrdersScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final orders = context.watch<CounterModel>().orders;
    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Counter orders', 'طلبات الكاونتر'))),
      body: orders.isEmpty
          ? Center(child: Text(tr(context, 'No counter orders yet', 'مفيش طلبات لسه')))
          : ListView(
              children: [
                for (final o in orders)
                  ListTile(
                    leading: Icon(o.counter == CounterType.butcher ? Icons.set_meal : Icons.lunch_dining),
                    title: Text('${counterName(context, o.counter)} · ${o.pickupCode}'),
                    subtitle: Text(counterStatusText(context, o)),
                    trailing: Text(money(context, o.capturedAmount ?? o.estimatedTotal)),
                    onTap: () => Navigator.of(context)
                        .push(MaterialPageRoute(builder: (_) => CounterOrderScreen(orderId: o.id))),
                  ),
              ],
            ),
    );
  }
}

/// What the counter tablet shows: incoming orders and the buttons staff
/// press. "Ready" asks for the weighed amount and triggers the notification.
class StaffCounterScreen extends StatelessWidget {
  const StaffCounterScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final counter = context.watch<CounterModel>();
    final active = counter.active.where((o) => !o.waitingForArrival).toList();
    final waiting = counter.active.where((o) => o.waitingForArrival).toList();
    final ar = isArabic(context);
    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Counter staff (tablet)', 'شاشة الكاونتر (تابلت)'))),
      body: ListView(
        padding: const EdgeInsets.all(12),
        children: [
          SwitchListTile(
            title: Text(tr(context, 'Play the staff automatically (demo)', 'خلّي الموظف يشتغل لوحده (تجربة)')),
            value: counter.simulateStaff,
            onChanged: counter.setSimulateStaff,
          ),
          if (active.isEmpty && waiting.isEmpty)
            Padding(
              padding: const EdgeInsets.all(24),
              child: Center(child: Text(tr(context, 'No orders right now', 'مفيش طلبات دلوقتي'))),
            ),
          for (final o in active)
            Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('${counterName(context, o.counter)} · ${o.pickupCode}',
                        style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18)),
                    Text(counterStatusText(context, o)),
                    for (final l in o.lines)
                      Text('• ${l.item.name(ar)} ${kgLabel(context, l.requestedKg)} — ${l.describe(ar)}'),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 8,
                      children: [
                        if (o.status == CounterOrderStatus.placed)
                          FilledButton(onPressed: () => counter.accept(o), child: Text(tr(context, 'Accept', 'قبول'))),
                        if (o.status == CounterOrderStatus.accepted)
                          FilledButton(onPressed: () => counter.startPreparing(o), child: Text(tr(context, 'Start', 'ابدأ'))),
                        if (o.status == CounterOrderStatus.preparing)
                          FilledButton(
                            onPressed: () => _weighAndReady(context, counter, o),
                            child: Text(tr(context, 'Weigh & mark ready', 'وزن وجاهز')),
                          ),
                        if (o.status == CounterOrderStatus.ready)
                          FilledButton(
                            onPressed: () => counter.markCollected(o),
                            child: Text(tr(context, 'Handed over', 'اتسلّم')),
                          ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          if (waiting.isNotEmpty) ...[
            SectionTitle(tr(context, 'Waiting for the customer to arrive', 'مستنيين العميل يوصل')),
            for (final o in waiting)
              ListTile(
                title: Text('${counterName(context, o.counter)} · ${o.pickupCode}'),
                subtitle: Text(o.lines.map((l) => l.item.name(ar)).join(', ')),
              ),
          ],
        ],
      ),
    );
  }

  Future<void> _weighAndReady(BuildContext context, CounterModel counter, CounterOrder o) async {
    final ctrls = {for (final l in o.lines) l: TextEditingController(text: l.requestedKg.toStringAsFixed(3))};
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(tr(context, 'Weights from the scale (kg)', 'الوزن من الميزان (كجم)')),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (final e in ctrls.entries)
              TextField(
                controller: e.value,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: InputDecoration(labelText: e.key.item.name(context.read<SessionModel>().arabic)),
              ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(tr(context, 'Cancel', 'إلغاء'))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(tr(context, 'Ready', 'جاهز'))),
        ],
      ),
    );
    if (ok == true) {
      await counter.markReady(o, weights: {
        for (final e in ctrls.entries) e.key: double.tryParse(e.value.text) ?? e.key.requestedKg,
      });
    }
    for (final c in ctrls.values) {
      c.dispose();
    }
  }
}
