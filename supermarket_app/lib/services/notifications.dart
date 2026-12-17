import 'package:flutter/foundation.dart';

class AppNotification {
  AppNotification({
    required this.titleEn,
    required this.titleAr,
    required this.bodyEn,
    required this.bodyAr,
    this.orderId,
    DateTime? at,
  }) : at = at ?? DateTime.now();

  final String titleEn;
  final String titleAr;
  final String bodyEn;
  final String bodyAr;
  final String? orderId;
  final DateTime at;
  bool read = false;

  String title(bool arabic) => arabic ? titleAr : titleEn;
  String body(bool arabic) => arabic ? bodyAr : bodyEn;
}

/// In-app inbox plus the hook the UI listens to for banners.
///
/// In production the backend sends the same message through Firebase Cloud
/// Messaging (and Huawei Push Kit for phones without Google services), with
/// an SMS or WhatsApp fallback for "your order is ready". The "ready"
/// message is triggered by counter staff, never by a timer.
class NotificationCenter extends ChangeNotifier {
  final List<AppNotification> items = [];
  AppNotification? latest;

  int get unread => items.where((n) => !n.read).length;

  void push(AppNotification n) {
    items.insert(0, n);
    latest = n;
    notifyListeners();
  }

  void markAllRead() {
    for (final n in items) {
      n.read = true;
    }
    notifyListeners();
  }

  /// Called by the UI after it shows the banner for [latest].
  void consumeLatest() {
    latest = null;
  }
}
