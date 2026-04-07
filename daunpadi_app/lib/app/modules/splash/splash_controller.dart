import 'package:flutter/foundation.dart';
import 'package:get/get.dart';
import '../../data/services/storage_service.dart';
import '../../data/services/api_service.dart';
import '../../routes/app_routes.dart';

class SplashController extends GetxController {
  @override
  void onInit() {
    super.onInit();
    debugPrint('[SplashController] onInit called');
  }

  @override
  void onReady() {
    super.onReady();
    debugPrint('[SplashController] onReady called');
    _navigateToNext();
  }

  void _navigateToNext() {
    debugPrint('[SplashController] Starting navigation delay...');
    Future.delayed(const Duration(seconds: 2), () {
      debugPrint('[SplashController] Delay complete, navigating...');
      try {
        final isOnboardingComplete = StorageService.isOnboardingComplete;
        final isLoggedIn = ApiService.to.isLoggedIn;
        debugPrint(
          '[SplashController] isOnboardingComplete: $isOnboardingComplete',
        );
        debugPrint('[SplashController] isLoggedIn: $isLoggedIn');

        if (!isOnboardingComplete) {
          debugPrint('[SplashController] Going to onboarding');
          Get.offAllNamed(Routes.onboarding);
        } else if (!isLoggedIn) {
          debugPrint('[SplashController] Going to auth');
          Get.offAllNamed(Routes.auth);
        } else {
          debugPrint('[SplashController] Going to home');
          Get.offAllNamed(Routes.home);
        }
      } catch (e) {
        debugPrint('[SplashController] Error: $e');
        Get.offAllNamed(Routes.onboarding);
      }
    });
  }
}
