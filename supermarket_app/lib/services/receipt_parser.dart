import 'text_normalizer.dart';

class ParsedReceiptLine {
  const ParsedReceiptLine({
    required this.name,
    required this.quantity,
    required this.lineTotal,
    required this.raw,
    this.unitPrice,
    this.barcode,
  });

  final String name;
  final double quantity;
  final double lineTotal;
  final double? unitPrice;
  final String? barcode;
  final String raw;
}

class ParsedReceipt {
  const ParsedReceipt({required this.lines, this.total, this.date});

  final List<ParsedReceiptLine> lines;
  final double? total;
  final DateTime? date;

  double get linesSum => lines.fold(0.0, (s, l) => s + l.lineTotal);

  /// A receipt whose lines add up to the printed total is very likely read
  /// correctly; used to decide whether to ask the customer to review it.
  bool get totalsAgree => total != null && (linesSum - total!).abs() < 0.05;
}

/// Turns OCR text from a photographed supermarket receipt into item lines.
///
/// Handles the common layouts printed by supermarket POS systems:
///   JUHAYNA MILK 1L        2 x 38.50     77.00
///   TOMATOES KG    1.250 x 18.00         22.50
///   6221007012345 RICE DOHA 1KG          42.00
///   لبن جهينة ١ لتر                     ٣٨٫٥٠
class ReceiptParser {
  const ReceiptParser();

  static final _skip = RegExp(
    r'(sub ?total|total|vat|tax|cash|change|visa|master|card|tender|balance|'
    r'discount|items|qty|thank|tel|invoice|receipt|cashier|'
    r'الاجمالي|الإجمالي|اجمالي|ضريبه|ضريبة|نقدي|نقدا|الباقي|باقي|خصم|شكرا|فاتوره|فاتورة|الكاشير)',
    caseSensitive: false,
  );
  static final _total = RegExp(
    r'(^|\s)(total|grand total|net total|الاجمالي|الإجمالي|اجمالي|الصافي)\b',
    caseSensitive: false,
  );
  static final _money = RegExp(r'(\d{1,6}(?:,\d{3})*\.\d{2})\s*$');
  static final _qtyTimesPrice =
      RegExp(r'(\d+(?:\.\d{1,3})?)\s*[xX×*@]\s*(\d{1,6}(?:,\d{3})*\.\d{2})');
  static final _barcode = RegExp(r'^\s*(\d{8,14})\s+');
  static final _date = RegExp(r'(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})');

  ParsedReceipt parse(String ocrText) {
    final lines = <ParsedReceiptLine>[];
    double? total;
    DateTime? date;

    for (final rawLine in ocrText.split('\n')) {
      final line = TextNormalizer.westernDigits(rawLine).trim();
      if (line.isEmpty) continue;

      date ??= _parseDate(line);

      final moneyMatch = _money.firstMatch(line);
      if (_total.hasMatch(line) && !RegExp('sub', caseSensitive: false).hasMatch(line)) {
        if (moneyMatch != null) total = _toDouble(moneyMatch.group(1)!);
        continue;
      }
      if (_skip.hasMatch(line) || moneyMatch == null) continue;

      final lineTotal = _toDouble(moneyMatch.group(1)!);
      var body = line.substring(0, moneyMatch.start).trim();

      String? barcode;
      final bc = _barcode.firstMatch(body);
      if (bc != null) {
        barcode = bc.group(1);
        body = body.substring(bc.end).trim();
      }

      var quantity = 1.0;
      double? unitPrice;
      final qp = _qtyTimesPrice.firstMatch(body);
      if (qp != null) {
        quantity = double.parse(qp.group(1)!);
        unitPrice = _toDouble(qp.group(2)!);
        body = body.substring(0, qp.start).trim();
      }

      final name = body.replaceAll(RegExp(r'\s{2,}'), ' ').trim();
      if (name.isEmpty || lineTotal <= 0) continue;

      lines.add(ParsedReceiptLine(
        name: name,
        quantity: quantity,
        unitPrice: unitPrice,
        lineTotal: lineTotal,
        barcode: barcode,
        raw: rawLine.trim(),
      ));
    }
    return ParsedReceipt(lines: lines, total: total, date: date);
  }

  static double _toDouble(String s) => double.parse(s.replaceAll(',', ''));

  static DateTime? _parseDate(String line) {
    final m = _date.firstMatch(line);
    if (m == null) return null;
    final d = int.parse(m.group(1)!);
    final mo = int.parse(m.group(2)!);
    var y = int.parse(m.group(3)!);
    if (y < 100) y += 2000;
    if (d < 1 || d > 31 || mo < 1 || mo > 12) return null;
    return DateTime(y, mo, d);
  }
}
