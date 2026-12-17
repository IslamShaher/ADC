import 'package:flutter_test/flutter_test.dart';
import 'package:hypermarket_app/core/money.dart';
import 'package:hypermarket_app/services/member_token.dart';
import 'package:hypermarket_app/services/receipt_qr.dart';

void main() {
  group('Money', () {
    test('formats English and Arabic', () {
      expect(const Money(123450).format(), 'EGP 1,234.50');
      expect(const Money(123450).format(arabic: true), '1,234.50 ج.م');
      expect(Money.fromPounds(18) * 1.5, const Money(2700));
    });
  });

  group('MemberToken', () {
    const token = MemberToken(customerId: 'C1000', deviceSecret: 's3cret');
    final now = DateTime.utc(2026, 12, 17, 10, 2);

    test('verifies a fresh code and identifies the customer', () {
      final code = token.generate(now);
      expect(code, startsWith('HM1.C1000.'));
      expect(MemberToken.verify(code, now, (_) => 's3cret'), 'C1000');
    });

    test('accepts the previous slot but not older codes', () {
      final code = token.generate(now);
      expect(MemberToken.verify(code, now.add(const Duration(minutes: 5)), (_) => 's3cret'), 'C1000');
      expect(MemberToken.verify(code, now.add(const Duration(minutes: 11)), (_) => 's3cret'), isNull);
    });

    test('rejects tampered codes and wrong secrets', () {
      final code = token.generate(now);
      expect(MemberToken.verify(code.replaceFirst('C1000', 'C1001'), now, (_) => 's3cret'), isNull);
      expect(MemberToken.verify(code, now, (_) => 'other'), isNull);
      expect(MemberToken.verify('garbage', now, (_) => 's3cret'), isNull);
    });
  });

  group('ReceiptQrPayload', () {
    test('parses our store receipt QR', () {
      final p = ReceiptQrPayload.parse('HMR1|NC01|48213|202612171030|29550|abc123');
      expect(p, isA<StoreReceiptQr>());
      final q = p as StoreReceiptQr;
      expect(q.claimKey, 'NC01/48213');
      expect(q.issuedAt, DateTime(2026, 12, 17, 10, 30));
      expect(q.totalPiasters, 29550);
    });

    test('recognises an Egyptian ETA e-receipt link and its UUID', () {
      final uuid = 'a' * 64;
      final p = ReceiptQrPayload.parse('https://invoicing.eta.gov.eg/receipts/search/$uuid/share/2026-12-17');
      expect(p, isA<EgyptEReceiptQr>());
      expect((p as EgyptEReceiptQr).uuid, uuid);
    });

    test('decodes a Saudi ZATCA TLV QR', () {
      final raw = ZatcaReceiptQr.encode(
        sellerName: 'هايبر الرياض',
        vatNumber: '310123456700003',
        timestampIso: '2026-12-17T10:30:00Z',
        total: '115.00',
        vat: '15.00',
      );
      final p = ReceiptQrPayload.parse(raw);
      expect(p, isA<ZatcaReceiptQr>());
      final z = p as ZatcaReceiptQr;
      expect(z.sellerName, 'هايبر الرياض');
      expect(z.vatNumber, '310123456700003');
      expect(z.total, '115.00');
      expect(z.vat, '15.00');
      expect(z.timestamp, DateTime.utc(2026, 12, 17, 10, 30));
    });

    test('anything else is unknown', () {
      expect(ReceiptQrPayload.parse('https://example.com'), isA<UnknownQr>());
      expect(ReceiptQrPayload.parse('hello'), isA<UnknownQr>());
    });
  });
}
