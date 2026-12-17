import 'package:flutter/foundation.dart';

import '../data/backend.dart';
import '../models/customer.dart';

class SessionModel extends ChangeNotifier {
  SessionModel(this.backend, {bool arabic = false}) : _arabic = arabic;

  final BackendApi backend;
  bool _arabic;
  Customer? customer;

  bool get arabic => _arabic;
  bool get signedIn => customer != null;

  void setArabic(bool value) {
    if (_arabic == value) return;
    _arabic = value;
    notifyListeners();
  }

  Future<void> requestOtp(String phone) => backend.requestOtp(phone);

  Future<void> verify(String phone, String code, {String name = ''}) async {
    customer = await backend.verifyOtp(phone, code, name: name);
    notifyListeners();
  }

  void signOut() {
    customer = null;
    notifyListeners();
  }
}
