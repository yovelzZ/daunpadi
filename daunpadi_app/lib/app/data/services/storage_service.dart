import 'package:shared_preferences/shared_preferences.dart';
import '../../core/constants/app_constants.dart';

class StorageService {
  static SharedPreferences? _prefs;
  static const String _keyLoggedIn = 'is_logged_in';
  static const String _keyAccessToken = 'access_token';
  static const String _keyRefreshToken = 'refresh_token';

  static Future<void> init() async {
    _prefs = await SharedPreferences.getInstance();
  }

  static bool get isOnboardingComplete {
    return _prefs?.getBool(AppConstants.keyOnboardingComplete) ?? false;
  }

  static Future<void> setOnboardingComplete() async {
    await _prefs?.setBool(AppConstants.keyOnboardingComplete, true);
  }

  static bool get isLoggedIn {
    return _prefs?.getBool(_keyLoggedIn) ?? false;
  }

  static Future<void> setLoggedIn(bool value) async {
    await _prefs?.setBool(_keyLoggedIn, value);
  }

  // Token management
  static String? getAccessToken() {
    return _prefs?.getString(_keyAccessToken);
  }

  static Future<void> setAccessToken(String token) async {
    await _prefs?.setString(_keyAccessToken, token);
  }

  static String? getRefreshToken() {
    return _prefs?.getString(_keyRefreshToken);
  }

  static Future<void> setRefreshToken(String token) async {
    await _prefs?.setString(_keyRefreshToken, token);
  }

  static Future<void> clearTokens() async {
    await _prefs?.remove(_keyAccessToken);
    await _prefs?.remove(_keyRefreshToken);
  }

  static String? get lastScan {
    return _prefs?.getString(AppConstants.keyLastScan);
  }

  static Future<void> setLastScan(String scanData) async {
    await _prefs?.setString(AppConstants.keyLastScan, scanData);
  }

  static Future<void> clearAll() async {
    await _prefs?.clear();
  }
}
