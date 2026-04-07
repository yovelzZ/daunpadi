import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../routes/app_routes.dart';
import '../../core/constants/app_constants.dart';
import '../../data/services/api_service.dart';
import '../../data/models/user_model.dart';

class HomeController extends GetxController {
  final selectedDiseaseIndex = (-1).obs;
  final RxBool isBackendConnected = true.obs;
  final RxBool isCheckingConnection = false.obs;

  ApiService get _apiService => ApiService.to;

  RxBool get isLoggedInObs => _apiService.isLoggedInObs;
  bool get isLoggedIn => _apiService.isLoggedIn;
  Rx<UserModel?> get currentUser => _apiService.currentUser;

  @override
  void onInit() {
    super.onInit();
    _checkBackendConnection();
  }

  /// Check backend connection on startup
  Future<void> _checkBackendConnection() async {
    isCheckingConnection.value = true;
    try {
      final connected = await _apiService.checkHealth();
      isBackendConnected.value = connected;

      if (!connected) {
        Get.snackbar(
          'Koneksi Server',
          'Tidak dapat terhubung ke server. Beberapa fitur mungkin tidak berfungsi.',
          snackPosition: SnackPosition.TOP,
          backgroundColor: Colors.orange,
          colorText: Colors.white,
          duration: const Duration(seconds: 5),
          icon: const Icon(Icons.wifi_off, color: Colors.white),
          margin: const EdgeInsets.all(16),
        );
      }
    } catch (e) {
      isBackendConnected.value = false;
      debugPrint('[HomeController] Backend connection check error: $e');
    } finally {
      isCheckingConnection.value = false;
    }
  }

  /// Retry backend connection
  Future<void> retryConnection() async {
    await _checkBackendConnection();
    if (isBackendConnected.value) {
      Get.snackbar(
        'Terhubung',
        'Berhasil terhubung ke server!',
        snackPosition: SnackPosition.TOP,
        backgroundColor: Colors.green,
        colorText: Colors.white,
        duration: const Duration(seconds: 2),
        icon: const Icon(Icons.check_circle, color: Colors.white),
        margin: const EdgeInsets.all(16),
      );
    }
  }

  List<DiseaseInfo> get diseases => [
    DiseaseInfo(
      name: 'Bacterial leaf blight',
      icon: '🦠',
      color: 0xFFE57373,
      description:
          AppConstants.diseaseInfo['Bacterial leaf blight']!['description']!,
    ),
    DiseaseInfo(
      name: 'Brown spot',
      icon: '🍂',
      color: 0xFFFFB74D,
      description: AppConstants.diseaseInfo['Brown spot']!['description']!,
    ),
    DiseaseInfo(
      name: 'Leaf smut',
      icon: '🌿',
      color: 0xFF7986CB,
      description: AppConstants.diseaseInfo['Leaf smut']!['description']!,
    ),
  ];

  void navigateToUpload() {
    Get.toNamed(Routes.upload);
  }

  void navigateToHistory() {
    Get.toNamed(Routes.history);
  }

  void navigateToRealtimeCamera() {
    Get.toNamed(Routes.realtimeCamera);
  }

  void navigateToAuth() {
    Get.toNamed(Routes.auth);
  }

  void selectDisease(int index) {
    if (selectedDiseaseIndex.value == index) {
      selectedDiseaseIndex.value = -1;
    } else {
      selectedDiseaseIndex.value = index;
    }
  }

  Future<void> logout() async {
    final confirmed = await Get.dialog<bool>(
      AlertDialog(
        title: const Text('Logout?'),
        content: const Text('Apakah Anda yakin ingin keluar?'),
        actions: [
          TextButton(
            onPressed: () => Get.back(result: false),
            child: const Text('Batal'),
          ),
          TextButton(
            onPressed: () => Get.back(result: true),
            style: TextButton.styleFrom(foregroundColor: Colors.red),
            child: const Text('Logout'),
          ),
        ],
      ),
    );

    if (confirmed == true) {
      await _apiService.signOut();
      Get.offAllNamed(Routes.auth);
    }
  }
}

class DiseaseInfo {
  final String name;
  final String icon;
  final int color;
  final String description;

  DiseaseInfo({
    required this.name,
    required this.icon,
    required this.color,
    required this.description,
  });
}
