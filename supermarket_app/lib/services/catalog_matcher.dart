import '../models/product.dart';
import 'receipt_parser.dart';
import 'text_normalizer.dart';

class ProductMatch {
  const ProductMatch({required this.line, this.product, this.confidence = 0});

  final ParsedReceiptLine line;
  final Product? product;

  /// 1.0 for a barcode match; token overlap ratio otherwise.
  final double confidence;

  bool get isConfident => product != null && confidence >= CatalogMatcher.confidentAt;
}

/// Matches receipt lines to catalog products: barcode first, then fuzzy
/// matching of the printed name against English and Arabic names and the
/// short aliases POS systems print.
class CatalogMatcher {
  CatalogMatcher(this.products);

  final List<Product> products;

  static const double acceptAt = 0.5;
  static const double confidentAt = 0.75;

  ProductMatch match(ParsedReceiptLine line) {
    if (line.barcode != null) {
      for (final p in products) {
        if (p.barcode == line.barcode) {
          return ProductMatch(line: line, product: p, confidence: 1);
        }
      }
    }

    final lineTokens = _meaningful(TextNormalizer.tokens(line.name));
    if (lineTokens.isEmpty) return ProductMatch(line: line);

    Product? best;
    var bestScore = 0.0;
    for (final p in products) {
      for (final candidate in [p.nameEn, p.nameAr, ...p.aliases]) {
        final score = _score(lineTokens, _meaningful(TextNormalizer.tokens(candidate)));
        if (score > bestScore) {
          bestScore = score;
          best = p;
        }
      }
    }
    if (bestScore < acceptAt) return ProductMatch(line: line, confidence: bestScore);
    return ProductMatch(line: line, product: best, confidence: bestScore);
  }

  List<ProductMatch> matchAll(List<ParsedReceiptLine> lines) => lines.map(match).toList();

  /// Share of tokens on both sides that found a partner (Dice-style).
  static double _score(List<String> a, List<String> b) {
    if (a.isEmpty || b.isEmpty) return 0;
    final usedB = <int>{};
    var matched = 0;
    for (final ta in a) {
      for (var j = 0; j < b.length; j++) {
        if (usedB.contains(j)) continue;
        if (TextNormalizer.tokensMatch(ta, b[j])) {
          usedB.add(j);
          matched++;
          break;
        }
      }
    }
    return 2 * matched / (a.length + b.length);
  }

  static const _noise = {'kg', 'pcs', 'pc', 'x', 'ك', 'كجم', 'كيلو'};

  static List<String> _meaningful(List<String> tokens) =>
      tokens.where((t) => !_noise.contains(t)).toList();
}
