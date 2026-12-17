import 'package:flutter_test/flutter_test.dart';
import 'package:hypermarket_app/data/seed.dart' as seed;
import 'package:hypermarket_app/services/catalog_matcher.dart';
import 'package:hypermarket_app/services/receipt_parser.dart';
import 'package:hypermarket_app/services/text_normalizer.dart';

void main() {
  const parser = ReceiptParser();

  group('TextNormalizer', () {
    test('converts Arabic-Indic digits and separators', () {
      expect(TextNormalizer.westernDigits('٢٤٫٥٠'), '24.50');
      expect(TextNormalizer.westernDigits('۱۲۳'), '123');
    });

    test('unifies Arabic letter forms', () {
      expect(TextNormalizer.normalize('أرز الضحى'), TextNormalizer.normalize('ارز الضحي'));
      expect(TextNormalizer.normalize('جبنة'), 'جبنه');
    });

    test('matches receipt abbreviations', () {
      expect(TextNormalizer.tokensMatch('mlk', 'milk'), isTrue);
      expect(TextNormalizer.tokensMatch('sunfl', 'sunflower'), isTrue);
      expect(TextNormalizer.tokensMatch('chkn', 'chicken'), isTrue);
      expect(TextNormalizer.tokensMatch('oil', 'olive'), isFalse);
    });
  });

  group('ReceiptParser', () {
    final receipt = parser.parse(seed.sampleReceiptText);

    test('reads item lines and skips totals, VAT and payment lines', () {
      expect(receipt.lines.map((l) => l.lineTotal), [84.0, 45.0, 27.0, 140.0, 24.0, 45.0]);
      expect(receipt.lines.any((l) => l.name.contains('TOTAL')), isFalse);
    });

    test('reads quantity × unit price and weights', () {
      final milk = receipt.lines.first;
      expect(milk.quantity, 2);
      expect(milk.unitPrice, 42.0);
      final tomato = receipt.lines[2];
      expect(tomato.quantity, 1.5);
      expect(tomato.name, 'TOMATO KG');
    });

    test('reads barcodes, Arabic lines, the total and the date', () {
      expect(receipt.lines[1].barcode, '6221007012345');
      expect(receipt.lines[1].name, 'RICE DOHA 1KG');
      expect(receipt.lines[4].lineTotal, 24.0);
      expect(receipt.total, 365.0);
      expect(receipt.totalsAgree, isTrue);
      expect(receipt.date, DateTime(2026, 12, 14));
    });
  });

  group('CatalogMatcher', () {
    final matcher = CatalogMatcher(seed.products);
    final matches = matcher.matchAll(parser.parse(seed.sampleReceiptText).lines);

    test('matches every sample line to the right product', () {
      expect(matches.map((m) => m.product?.id), ['milk', 'rice', 'tomatoes', 'oil', 'beans', 'chipsy']);
    });

    test('barcode matches are fully confident', () {
      expect(matches[1].confidence, 1.0);
      expect(matches[1].isConfident, isTrue);
    });

    test('unknown text is not forced onto a product', () {
      final m = matcher.match(const ParsedReceiptLine(name: 'GIFT WRAP SERVICE', quantity: 1, lineTotal: 5, raw: ''));
      expect(m.product, isNull);
    });
  });
}
