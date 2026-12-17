import 'dart:math' as math;

import '../models/product.dart';
import '../models/purchase.dart';

class BuyAgainSuggestion {
  const BuyAgainSuggestion({
    required this.product,
    required this.timesBought,
    required this.lastBought,
    required this.usualQuantity,
    required this.score,
    this.averageIntervalDays,
    this.dueInDays,
  });

  final Product product;
  final int timesBought;
  final DateTime lastBought;

  /// Median quantity per purchase, used as the default when adding to cart.
  final double usualQuantity;
  final double score;

  /// Average days between purchases, when bought at least twice.
  final double? averageIntervalDays;

  /// Negative when overdue, e.g. -3 means "usually bought 3 days ago".
  final int? dueInDays;

  bool get isDueSoon => dueInDays != null && dueInDays! <= 7;
}

/// Ranks the products a customer is likely to need again, from every
/// purchase saved under their phone number (in store and in the app).
///
/// The score mixes three signals:
///  * frequency: how many separate trips included the product;
///  * recency: recent purchases matter more than old ones;
///  * due-ness: how close we are to the product's usual repurchase interval.
class BuyAgainEngine {
  const BuyAgainEngine();

  List<BuyAgainSuggestion> rank({
    required List<Purchase> purchases,
    required Map<String, Product> catalog,
    required DateTime now,
    int limit = 12,
  }) {
    final dates = <String, List<DateTime>>{};
    final quantities = <String, List<double>>{};

    for (final purchase in purchases) {
      final seenInThisTrip = <String>{};
      for (final line in purchase.lines) {
        if (!catalog.containsKey(line.productId)) continue;
        quantities.putIfAbsent(line.productId, () => []).add(line.quantity);
        if (seenInThisTrip.add(line.productId)) {
          dates.putIfAbsent(line.productId, () => []).add(purchase.date);
        }
      }
    }

    final suggestions = <BuyAgainSuggestion>[];
    dates.forEach((productId, tripDates) {
      tripDates.sort();
      final last = tripDates.last;
      final daysSince = now.difference(last).inHours / 24.0;
      final times = tripDates.length;

      double? interval;
      int? dueIn;
      if (times >= 2) {
        final span = tripDates.last.difference(tripDates.first).inHours / 24.0;
        interval = span / (times - 1);
        if (interval < 1) interval = 1;
        dueIn = (interval - daysSince).round();
      }

      final frequency = math.log(1 + times) * 2.0;
      final recency = math.exp(-daysSince / 60.0);
      var dueness = 0.0;
      if (interval != null) {
        final ratio = daysSince / interval;
        // Peaks when we reach the usual interval, stays high when overdue,
        // and fades out when it is far too early.
        dueness = ratio >= 0.8 ? 1.5 : ratio * 1.5 / 0.8 * 0.6;
      }

      suggestions.add(BuyAgainSuggestion(
        product: catalog[productId]!,
        timesBought: times,
        lastBought: last,
        usualQuantity: _median(quantities[productId]!),
        score: frequency + recency + dueness,
        averageIntervalDays: interval,
        dueInDays: dueIn,
      ));
    });

    suggestions.sort((a, b) => b.score.compareTo(a.score));
    return suggestions.take(limit).toList();
  }

  /// The customer's usual basket for the next trip: items bought at least
  /// twice that are due within [withinDays].
  List<BuyAgainSuggestion> usualBasket(
    List<BuyAgainSuggestion> ranked, {
    int withinDays = 7,
  }) =>
      ranked
          .where((s) => s.timesBought >= 2 && s.dueInDays != null && s.dueInDays! <= withinDays)
          .toList();

  static double _median(List<double> values) {
    final sorted = [...values]..sort();
    final mid = sorted.length ~/ 2;
    return sorted.length.isOdd ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
  }
}
