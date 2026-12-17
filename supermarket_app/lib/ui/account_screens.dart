import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../core/theme.dart';
import '../services/member_token.dart';
import '../services/notifications.dart';
import '../state/purchases.dart';
import '../state/session.dart';
import 'common.dart';
import 'counter_screens.dart';

void openMemberCard(BuildContext context) {
  final signedIn = context.read<SessionModel>().signedIn;
  Navigator.of(context).push(MaterialPageRoute(
    builder: (_) => signedIn ? const MemberCardScreen() : const SignInScreen(next: MemberCardScreen()),
  ));
}

class AccountScreen extends StatelessWidget {
  const AccountScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final session = context.watch<SessionModel>();
    final unread = context.watch<NotificationCenter>().unread;
    final c = session.customer;
    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Account', 'حسابي'))),
      body: ListView(
        children: [
          if (c == null)
            ListTile(
              leading: const CircleAvatar(child: Icon(Icons.person_outline)),
              title: Text(tr(context, 'Sign in with your mobile number', 'سجّل برقم موبايلك')),
              subtitle: Text(tr(context, 'See what you bought in store and order it again', 'شوف اللي اشتريته من الفرع واطلبه تاني')),
              onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const SignInScreen())),
            )
          else
            ListTile(
              leading: const CircleAvatar(child: Icon(Icons.person)),
              title: Text(c.name.isEmpty ? c.phone : c.name),
              subtitle: Text(c.phone),
            ),
          ListTile(
            leading: const Icon(Icons.qr_code_2),
            title: Text(tr(context, 'My member QR', 'كود العضوية')),
            subtitle: Text(tr(context, 'Show it at the till to save your purchases', 'وريه للكاشير عشان مشترياتك تتحفظ')),
            onTap: () => openMemberCard(context),
          ),
          ListTile(
            leading: Badge(isLabelVisible: unread > 0, label: Text('$unread'), child: const Icon(Icons.notifications_outlined)),
            title: Text(tr(context, 'Notifications', 'الإشعارات')),
            onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const NotificationsScreen())),
          ),
          ListTile(
            leading: const Icon(Icons.receipt_long),
            title: Text(tr(context, 'Counter orders', 'طلبات الكاونتر')),
            onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CounterOrdersScreen())),
          ),
          SwitchListTile(
            secondary: const Icon(Icons.translate),
            title: const Text('العربية'),
            value: session.arabic,
            onChanged: session.setArabic,
          ),
          const Divider(),
          ListTile(
            leading: const Icon(Icons.tablet_mac),
            title: Text(tr(context, 'Counter staff screen (demo)', 'شاشة موظف الكاونتر (تجربة)')),
            subtitle: Text(tr(context, 'Accept, weigh and mark orders ready', 'استلام الطلبات ووزنها وتجهيزها')),
            onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const StaffCounterScreen())),
          ),
          if (c != null)
            ListTile(
              leading: const Icon(Icons.logout),
              title: Text(tr(context, 'Sign out', 'خروج')),
              onTap: session.signOut,
            ),
        ],
      ),
    );
  }
}

/// Phone number + one-time code. The number is the account: anything bought
/// at the till under it is already in the history on first sign-in.
class SignInScreen extends StatefulWidget {
  const SignInScreen({super.key, this.next});

  /// Screen to open after signing in, replacing this one.
  final Widget? next;

  @override
  State<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends State<SignInScreen> {
  final _phone = TextEditingController(text: '01001234567');
  final _code = TextEditingController();
  var _codeSent = false;
  var _busy = false;

  @override
  void dispose() {
    _phone.dispose();
    _code.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final session = context.read<SessionModel>();
    setState(() => _busy = true);
    try {
      if (!_codeSent) {
        await session.requestOtp(_phone.text.trim());
        setState(() => _codeSent = true);
      } else {
        await session.verify(_phone.text.trim(), _code.text.trim());
        if (!mounted) return;
        final nav = Navigator.of(context);
        if (widget.next != null) {
          nav.pushReplacement(MaterialPageRoute(builder: (_) => widget.next!));
        } else {
          nav.pop();
        }
      }
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Sign in', 'تسجيل الدخول'))),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text(tr(context, 'Use the number you give the cashier', 'استخدم الرقم اللي بتديه للكاشير'),
              style: Theme.of(context).textTheme.headlineSmall!.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: 8),
          Text(tr(context, 'Your past store purchases appear right away, and your cart fills with what you usually buy.',
              'مشترياتك القديمة من الفرع هتظهر على طول، والسلة هتتملا باللي بتشتريه عادةً.')),
          const SizedBox(height: 20),
          TextField(
            controller: _phone,
            enabled: !_codeSent,
            keyboardType: TextInputType.phone,
            decoration: InputDecoration(
              labelText: tr(context, 'Mobile number', 'رقم الموبايل'),
              prefixIcon: const Icon(Icons.phone_android),
            ),
          ),
          if (_codeSent) ...[
            const SizedBox(height: 12),
            TextField(
              controller: _code,
              autofocus: true,
              keyboardType: TextInputType.number,
              decoration: InputDecoration(
                labelText: tr(context, 'Code sent by SMS', 'الكود اللي وصلك في رسالة'),
                helperText: tr(context, 'Demo code: 1234', 'كود التجربة: 1234'),
                prefixIcon: const Icon(Icons.sms_outlined),
              ),
              onSubmitted: (_) => _submit(),
            ),
          ],
          const SizedBox(height: 20),
          FilledButton(
            onPressed: _busy ? null : _submit,
            child: _busy
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : Text(_codeSent ? tr(context, 'Confirm', 'تأكيد') : tr(context, 'Send code', 'ابعت الكود')),
          ),
          const SizedBox(height: 12),
          Text(
            tr(context, 'Demo number 01001234567 has six months of store purchases. Any other number starts empty.',
                'الرقم التجريبي 01001234567 عليه مشتريات ٦ شهور. أي رقم تاني بيبدأ فاضي.'),
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}

/// The QR shown at the till. It is generated on the phone and changes every
/// few minutes, so it works without internet and a screenshot expires.
class MemberCardScreen extends StatefulWidget {
  const MemberCardScreen({super.key});

  @override
  State<MemberCardScreen> createState() => _MemberCardScreenState();
}

class _MemberCardScreenState extends State<MemberCardScreen> {
  late Timer _tick;
  var _busy = false;

  @override
  void initState() {
    super.initState();
    _tick = Timer.periodic(const Duration(seconds: 1), (_) => setState(() {}));
  }

  @override
  void dispose() {
    _tick.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = context.watch<SessionModel>().customer;
    if (c == null) return const SignInScreen();
    final now = DateTime.now();
    final token = MemberToken(customerId: c.id, deviceSecret: c.deviceSecret).generate(now);
    final left = MemberToken.secondsLeft(now);
    final ar = isArabic(context);
    return Scaffold(
      backgroundColor: Brand.green,
      appBar: AppBar(
        backgroundColor: Brand.green,
        foregroundColor: Colors.white,
        title: Text(tr(context, 'Member QR', 'كود العضوية')),
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20)),
            child: Column(
              children: [
                Text(c.name.isEmpty ? c.phone : c.name,
                    style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: Colors.black87)),
                Text(c.phone, style: const TextStyle(color: Colors.black54)),
                const SizedBox(height: 12),
                QrImageView(data: token, size: 220, backgroundColor: Colors.white),
                const SizedBox(height: 8),
                Text(
                  tr(context, 'Refreshes in ${left ~/ 60}:${(left % 60).toString().padLeft(2, '0')}',
                      'بيتجدد بعد ${left ~/ 60}:${(left % 60).toString().padLeft(2, '0')}'),
                  style: const TextStyle(color: Colors.black54),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Text(
            tr(context, 'Show this to the cashier before paying. Every item is saved to My items, and member prices apply.',
                'وريه للكاشير قبل الدفع. كل الأصناف بتتحفظ في مشترياتي وبتاخد أسعار الأعضاء.'),
            style: const TextStyle(color: Colors.white, fontSize: 16),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 8),
          Text(
            tr(context, 'No app at hand? Just tell the cashier your number.', 'مش معاك التطبيق؟ قول رقمك للكاشير وخلاص.'),
            style: const TextStyle(color: Colors.white70),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 24),
          OutlinedButton.icon(
            style: OutlinedButton.styleFrom(foregroundColor: Colors.white, side: const BorderSide(color: Colors.white54)),
            onPressed: _busy
                ? null
                : () async {
                    setState(() => _busy = true);
                    try {
                      final p = await context.read<PurchasesModel>().simulateTillScan(token);
                      if (!context.mounted || p == null) return;
                      showInfo(context, ar ? 'الكاشير سجّل ${p.itemCount} صنف' : 'Cashier saved ${p.itemCount} items');
                    } catch (e) {
                      if (context.mounted) showError(context, e);
                    } finally {
                      if (mounted) setState(() => _busy = false);
                    }
                  },
            icon: const Icon(Icons.point_of_sale),
            label: Text(tr(context, 'Demo: the cashier scans this code', 'تجربة: الكاشير يمسح الكود')),
          ),
        ],
      ),
    );
  }
}

class NotificationsScreen extends StatelessWidget {
  const NotificationsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final center = context.watch<NotificationCenter>();
    final ar = isArabic(context);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (center.unread > 0) center.markAllRead();
    });
    return Scaffold(
      appBar: AppBar(title: Text(tr(context, 'Notifications', 'الإشعارات'))),
      body: center.items.isEmpty
          ? Center(child: Text(tr(context, 'No notifications', 'مفيش إشعارات')))
          : ListView(
              children: [
                for (final n in center.items)
                  ListTile(
                    leading: Icon(n.read ? Icons.notifications_none : Icons.notifications_active, color: Brand.green),
                    title: Text(n.title(ar)),
                    subtitle: Text(n.body(ar)),
                    onTap: n.orderId == null
                        ? null
                        : () => Navigator.of(context)
                            .push(MaterialPageRoute(builder: (_) => CounterOrderScreen(orderId: n.orderId!))),
                  ),
              ],
            ),
    );
  }
}
