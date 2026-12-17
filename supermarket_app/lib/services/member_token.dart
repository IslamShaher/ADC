import 'dart:convert';

import 'package:crypto/crypto.dart';

/// The QR the customer shows at the till so the POS can attach the basket
/// to their phone number.
///
/// Format: `HM1.<customerId>.<slot>.<sig>`
///  * slot = minutes since epoch / [slotMinutes], so the code changes every
///    few minutes and a screenshot can't be reused for long;
///  * sig  = first 12 hex chars of `HMAC-SHA256(deviceSecret, "<id>.<slot>")`.
///
/// The code is generated on the phone from a secret issued at sign-in, so
/// it works with no internet in the store (a common complaint about
/// loyalty apps). The POS sends it to the backend, which verifies it.
class MemberToken {
  const MemberToken({required this.customerId, required this.deviceSecret});

  static const slotMinutes = 5;

  final String customerId;
  final String deviceSecret;

  static int slotFor(DateTime time) =>
      time.toUtc().millisecondsSinceEpoch ~/ (slotMinutes * 60 * 1000);

  String generate(DateTime now) {
    final slot = slotFor(now);
    return 'HM1.$customerId.$slot.${_sign(deviceSecret, customerId, slot)}';
  }

  /// Seconds until the code on screen changes.
  static int secondsLeft(DateTime now) {
    final periodMs = slotMinutes * 60 * 1000;
    final ms = now.toUtc().millisecondsSinceEpoch;
    return ((periodMs - ms % periodMs) / 1000).ceil();
  }

  /// Backend-side check. Accepts the current and previous slot to allow for
  /// clock drift and a slow queue.
  static String? verify(
    String token,
    DateTime now,
    String Function(String customerId) secretFor,
  ) {
    final parts = token.split('.');
    if (parts.length != 4 || parts[0] != 'HM1') return null;
    final id = parts[1];
    final slot = int.tryParse(parts[2]);
    if (slot == null) return null;
    final current = slotFor(now);
    if (slot != current && slot != current - 1) return null;
    final expected = _sign(secretFor(id), id, slot);
    return expected == parts[3] ? id : null;
  }

  static String _sign(String secret, String id, int slot) {
    final mac = Hmac(sha256, utf8.encode(secret)).convert(utf8.encode('$id.$slot'));
    return mac.toString().substring(0, 12);
  }
}
