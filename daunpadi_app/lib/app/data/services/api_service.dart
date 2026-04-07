import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:get/get.dart';
import 'package:http/http.dart' as http;
import 'package:google_sign_in/google_sign_in.dart';
import '../../core/constants/api_constants.dart';
import '../models/user_model.dart';
import '../models/history_model.dart';
import 'storage_service.dart';

class ApiService extends GetxService {
  static ApiService get to => Get.find<ApiService>();

  final Rx<UserModel?> currentUser = Rx<UserModel?>(null);
  final RxBool isLoading = false.obs;
  final RxBool isLoggedInObs = false.obs;

  String? _accessToken;
  String? _refreshToken;

  /// Initialize API Service
  static Future<ApiService> init() async {
    final service = ApiService();

    // Load saved tokens
    final savedToken = StorageService.getAccessToken();
    final savedRefreshToken = StorageService.getRefreshToken();

    if (savedToken != null) {
      service._accessToken = savedToken;
      service._refreshToken = savedRefreshToken;
      service.isLoggedInObs.value = true;

      // Load user profile in background (don't block app startup)
      service._loadUserProfile();
    }

    return service;
  }

  /// Check backend connection health
  Future<bool> checkHealth() async {
    try {
      final url = Uri.parse('${ApiConstants.baseUrl}${ApiConstants.health}');
      final response = await http.get(url).timeout(const Duration(seconds: 5));

      if (response.statusCode == 200) {
        debugPrint('[ApiService] Backend health check: OK');
        return true;
      }
      debugPrint(
        '[ApiService] Backend health check failed: ${response.statusCode}',
      );
      return false;
    } catch (e) {
      debugPrint('[ApiService] Backend health check error: $e');
      return false;
    }
  }

  /// Check if user is logged in
  bool get isLoggedIn => isLoggedInObs.value;

  /// Get current user ID
  String? get userId => currentUser.value?.id;

  /// Get authorization headers
  Map<String, String> get _authHeaders {
    // Reload token from storage if null
    if (_accessToken == null) {
      _accessToken = StorageService.getAccessToken();
      _refreshToken = StorageService.getRefreshToken();
      debugPrint(
        '[ApiService] Reloaded token from storage: ${_accessToken != null}',
      );
    }

    return {
      'Content-Type': 'application/json',
      if (_accessToken != null) 'Authorization': 'Bearer $_accessToken',
    };
  }

  /// Make HTTP request with error handling
  Future<http.Response> _request(
    String method,
    String endpoint, {
    Map<String, dynamic>? body,
    bool requiresAuth = true,
  }) async {
    final url = Uri.parse('${ApiConstants.baseUrl}$endpoint');
    final headers = requiresAuth
        ? _authHeaders
        : {'Content-Type': 'application/json'};

    debugPrint('[ApiService] $method $url');
    debugPrint(
      '[ApiService] Token: ${_accessToken != null ? "present" : "null"}',
    );
    debugPrint('[ApiService] Headers: $headers');

    http.Response response;

    try {
      switch (method) {
        case 'GET':
          response = await http
              .get(url, headers: headers)
              .timeout(const Duration(seconds: 10));
          break;
        case 'POST':
          response = await http
              .post(url, headers: headers, body: jsonEncode(body))
              .timeout(const Duration(seconds: 10));
          break;
        case 'PUT':
          response = await http
              .put(url, headers: headers, body: jsonEncode(body))
              .timeout(const Duration(seconds: 10));
          break;
        case 'DELETE':
          response = await http
              .delete(url, headers: headers)
              .timeout(const Duration(seconds: 10));
          break;
        default:
          throw Exception('Invalid HTTP method');
      }
    } on SocketException catch (e) {
      debugPrint('[ApiService] Network error: $e');
      throw Exception('Tidak dapat terhubung ke server');
    } on http.ClientException catch (e) {
      debugPrint('[ApiService] Client error: $e');
      throw Exception('Koneksi gagal');
    } catch (e) {
      debugPrint('[ApiService] Request error: $e');
      rethrow;
    }

    debugPrint('[ApiService] Response: ${response.statusCode}');

    // Handle token refresh
    if (response.statusCode == 401 && requiresAuth && _refreshToken != null) {
      final refreshed = await _refreshAccessToken();
      if (refreshed) {
        return _request(
          method,
          endpoint,
          body: body,
          requiresAuth: requiresAuth,
        );
      } else {
        // Refresh failed - logout user so they can re-login
        debugPrint('[ApiService] Refresh failed, logging out user');
        await signOut();
      }
    }

    return response;
  }

  /// Refresh access token
  Future<bool> _refreshAccessToken() async {
    try {
      final response = await http.post(
        Uri.parse('${ApiConstants.baseUrl}${ApiConstants.authRefresh}'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $_refreshToken',
        },
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _accessToken = data['access_token'];
        await StorageService.setAccessToken(_accessToken!);
        return true;
      }
    } catch (e) {
      debugPrint('[ApiService] Token refresh error: $e');
    }

    // Refresh failed - don't auto-logout, let the API call handle 401
    debugPrint('[ApiService] Token refresh failed');
    return false;
  }

  /// Load user profile
  Future<void> _loadUserProfile() async {
    try {
      // Use direct HTTP request to avoid auto-logout on failure
      final url = Uri.parse('${ApiConstants.baseUrl}${ApiConstants.authMe}');
      final response = await http
          .get(url, headers: _authHeaders)
          .timeout(const Duration(seconds: 10));

      debugPrint('[ApiService] Load profile response: ${response.statusCode}');

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        currentUser.value = UserModel.fromJson(data['user']);
        debugPrint(
          '[ApiService] User profile loaded: ${currentUser.value?.email}',
        );
      } else if (response.statusCode == 401) {
        // Token invalid - try to refresh once
        debugPrint('[ApiService] Token invalid, trying to refresh...');
        final refreshed = await _refreshAccessTokenSilent();
        if (refreshed) {
          // Retry loading profile
          final retryResponse = await http
              .get(url, headers: _authHeaders)
              .timeout(const Duration(seconds: 10));
          if (retryResponse.statusCode == 200) {
            final data = jsonDecode(retryResponse.body);
            currentUser.value = UserModel.fromJson(data['user']);
          } else {
            // Still failed - mark flag but don't auto-logout
            debugPrint('[ApiService] Profile load failed after refresh');
          }
        } else {
          // Refresh failed - mark flag but don't auto-logout
          debugPrint('[ApiService] Token refresh failed silently');
        }
      }
    } catch (e) {
      debugPrint('[ApiService] Error loading profile: $e');
      // Don't logout on network errors, just log it
    }
  }

  /// Refresh token without auto-logout
  Future<bool> _refreshAccessTokenSilent() async {
    try {
      if (_refreshToken == null) return false;

      final response = await http.post(
        Uri.parse('${ApiConstants.baseUrl}${ApiConstants.authRefresh}'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $_refreshToken',
        },
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _accessToken = data['access_token'];
        await StorageService.setAccessToken(_accessToken!);
        return true;
      }
    } catch (e) {
      debugPrint('[ApiService] Silent token refresh error: $e');
    }
    return false;
  }

  // ==================== AUTH METHODS ====================

  /// Sign up with email and password
  Future<AuthResult> signUp({
    required String email,
    required String password,
    String? fullName,
  }) async {
    try {
      isLoading.value = true;

      final response = await _request(
        'POST',
        ApiConstants.authRegister,
        body: {'email': email, 'password': password, 'full_name': fullName},
        requiresAuth: false,
      );

      final data = jsonDecode(response.body);

      if (response.statusCode == 201) {
        _accessToken = data['access_token'];
        _refreshToken = data['refresh_token'];
        currentUser.value = UserModel.fromJson(data['user']);
        isLoggedInObs.value = true;

        await StorageService.setLoggedIn(true);
        await StorageService.setAccessToken(_accessToken!);
        await StorageService.setRefreshToken(_refreshToken!);

        return AuthResult.success(data['message'] ?? 'Akun berhasil dibuat!');
      }

      return AuthResult.error(data['error'] ?? 'Gagal membuat akun');
    } catch (e) {
      debugPrint('[ApiService] Sign up error: $e');
      return AuthResult.error('Terjadi kesalahan: $e');
    } finally {
      isLoading.value = false;
    }
  }

  /// Sign in with email and password
  Future<AuthResult> signIn({
    required String email,
    required String password,
  }) async {
    try {
      isLoading.value = true;

      final response = await _request(
        'POST',
        ApiConstants.authLogin,
        body: {'email': email, 'password': password},
        requiresAuth: false,
      );

      final data = jsonDecode(response.body);

      if (response.statusCode == 200) {
        _accessToken = data['access_token'];
        _refreshToken = data['refresh_token'];
        currentUser.value = UserModel.fromJson(data['user']);
        isLoggedInObs.value = true;

        await StorageService.setLoggedIn(true);
        await StorageService.setAccessToken(_accessToken!);
        await StorageService.setRefreshToken(_refreshToken!);

        return AuthResult.success(data['message'] ?? 'Login berhasil!');
      }

      return AuthResult.error(data['error'] ?? 'Email atau password salah');
    } catch (e) {
      debugPrint('[ApiService] Sign in error: $e');
      return AuthResult.error('Terjadi kesalahan: $e');
    } finally {
      isLoading.value = false;
    }
  }

  /// Sign in with Google
  Future<AuthResult> signInWithGoogle() async {
    try {
      isLoading.value = true;
      debugPrint('[ApiService] Starting Google sign in...');

      final GoogleSignIn googleSignIn = GoogleSignIn(
        scopes: ['email', 'profile'],
        // Web Client ID - untuk mendapatkan idToken yang valid untuk backend
        serverClientId:
            '1062281696775-0oiinno8dgd260o1445jbe5t14tvd1s1.apps.googleusercontent.com',
      );

      // Sign out first to ensure account picker is shown
      await googleSignIn.signOut();

      final GoogleSignInAccount? googleUser = await googleSignIn.signIn();

      if (googleUser == null) {
        debugPrint('[ApiService] User cancelled Google sign in');
        return AuthResult.error('Login dibatalkan');
      }

      debugPrint('[ApiService] Got Google user: ${googleUser.email}');

      final GoogleSignInAuthentication googleAuth =
          await googleUser.authentication;
      final String? idToken = googleAuth.idToken;

      if (idToken == null) {
        debugPrint('[ApiService] Failed to get ID token');
        return AuthResult.error('Gagal mendapatkan token dari Google');
      }

      debugPrint('[ApiService] Got ID token, sending to backend...');

      // Send ID token to backend for verification
      final response = await _request(
        'POST',
        ApiConstants.authGoogle,
        body: {'id_token': idToken},
        requiresAuth: false,
      );

      final data = jsonDecode(response.body);

      if (response.statusCode == 200) {
        _accessToken = data['access_token'];
        _refreshToken = data['refresh_token'];
        currentUser.value = UserModel.fromJson(data['user']);
        isLoggedInObs.value = true;

        await StorageService.setLoggedIn(true);
        await StorageService.setAccessToken(_accessToken!);
        await StorageService.setRefreshToken(_refreshToken!);

        debugPrint('[ApiService] Google sign in successful');
        return AuthResult.success(
          data['message'] ?? 'Login dengan Google berhasil!',
        );
      }

      return AuthResult.error(data['error'] ?? 'Gagal login dengan Google');
    } catch (e) {
      debugPrint('[ApiService] Google sign in error: $e');
      return AuthResult.error('Terjadi kesalahan: $e');
    } finally {
      isLoading.value = false;
    }
  }

  /// Sign out
  Future<void> signOut() async {
    try {
      isLoading.value = true;

      _accessToken = null;
      _refreshToken = null;
      currentUser.value = null;
      isLoggedInObs.value = false;

      await StorageService.setLoggedIn(false);
      await StorageService.clearTokens();
    } catch (e) {
      debugPrint('[ApiService] Sign out error: $e');
    } finally {
      isLoading.value = false;
    }
  }

  // ==================== HISTORY METHODS ====================

  /// Save classification to history
  Future<bool> saveClassification({
    required String diseaseLabel,
    required double confidence,
    required Map<String, double> allProbabilities,
    File? imageFile,
  }) async {
    try {
      debugPrint('[ApiService] saveClassification called');
      debugPrint('[ApiService] isLoggedIn: $isLoggedIn');
      debugPrint('[ApiService] Token exists: ${_accessToken != null}');

      if (!isLoggedIn) {
        debugPrint('[ApiService] User not logged in');
        return false;
      }

      String? imageUrl;

      // Upload image if provided
      if (imageFile != null && await imageFile.exists()) {
        debugPrint('[ApiService] Image file exists, uploading...');
        imageUrl = await _uploadImage(imageFile);
        debugPrint('[ApiService] Image URL after upload: $imageUrl');
      }

      // Create history record
      final response = await _request(
        'POST',
        ApiConstants.history,
        body: {
          'disease_label': diseaseLabel,
          'confidence': confidence,
          'image_url': imageUrl,
          'all_probabilities': allProbabilities,
        },
      );

      if (response.statusCode == 201) {
        debugPrint('[ApiService] Classification saved successfully');
        return true;
      }

      debugPrint(
        '[ApiService] Failed to save classification: ${response.body}',
      );
      return false;
    } catch (e) {
      debugPrint('[ApiService] Error saving classification: $e');
      return false;
    }
  }

  /// Upload image to server
  Future<String?> _uploadImage(File imageFile) async {
    try {
      debugPrint('[ApiService] Starting image upload...');

      // Reload token from storage if null
      if (_accessToken == null) {
        _accessToken = StorageService.getAccessToken();
        debugPrint('[ApiService] Reloaded token from storage for upload');
      }

      debugPrint(
        '[ApiService] Upload token: ${_accessToken != null ? "present" : "null"}',
      );

      final uri = Uri.parse(
        '${ApiConstants.baseUrl}${ApiConstants.uploadImage}',
      );
      final request = http.MultipartRequest('POST', uri);

      if (_accessToken != null) {
        request.headers['Authorization'] = 'Bearer $_accessToken';
      } else {
        debugPrint('[ApiService] WARNING: No access token for upload!');
        return null;
      }

      request.files.add(
        await http.MultipartFile.fromPath('image', imageFile.path),
      );

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode == 201) {
        final data = jsonDecode(response.body);
        final imageUrl = '${ApiConstants.baseUrl}${data['image_url']}';
        debugPrint('[ApiService] Image uploaded successfully: $imageUrl');
        return imageUrl;
      }

      debugPrint('[ApiService] Image upload failed: ${response.body}');
      return null;
    } catch (e) {
      debugPrint('[ApiService] Error uploading image: $e');
      return null;
    }
  }

  /// Get classification history
  Future<List<HistoryModel>> getHistory({int limit = 50}) async {
    try {
      if (!isLoggedIn) {
        throw Exception('Silakan login terlebih dahulu');
      }

      final response = await _request(
        'GET',
        '${ApiConstants.history}?limit=$limit',
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        return (data['histories'] as List)
            .map((json) => HistoryModel.fromJson(json))
            .toList();
      }

      if (response.statusCode == 401) {
        // Token expired - user already logged out by _request
        throw Exception('Sesi telah berakhir, silakan login kembali');
      }

      return [];
    } catch (e) {
      debugPrint('[ApiService] Error getting history: $e');
      rethrow;
    }
  }

  /// Delete history item
  Future<bool> deleteHistory(String historyId) async {
    try {
      final response = await _request(
        'DELETE',
        '${ApiConstants.history}/$historyId',
      );

      return response.statusCode == 200;
    } catch (e) {
      debugPrint('[ApiService] Error deleting history: $e');
      return false;
    }
  }

  /// Clear all history
  Future<bool> clearAllHistory() async {
    try {
      if (!isLoggedIn) return false;

      final response = await _request('DELETE', ApiConstants.historyClear);

      return response.statusCode == 200;
    } catch (e) {
      debugPrint('[ApiService] Error clearing history: $e');
      return false;
    }
  }
}

class AuthResult {
  final bool isSuccess;
  final String message;

  AuthResult._({required this.isSuccess, required this.message});

  factory AuthResult.success(String message) =>
      AuthResult._(isSuccess: true, message: message);

  factory AuthResult.error(String message) =>
      AuthResult._(isSuccess: false, message: message);
}
