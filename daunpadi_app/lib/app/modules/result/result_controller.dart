import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:get/get.dart';
import '../../data/models/classification_result.dart';
import '../../data/services/api_service.dart';
import '../../core/constants/app_constants.dart';
import '../../routes/app_routes.dart';

class ResultController extends GetxController {
  late ClassificationResult result;
  final RxBool isSaving = false.obs;
  final RxBool isSaved = false.obs;

  @override
  void onInit() {
    super.onInit();
    result = Get.arguments as ClassificationResult;
    _saveToHistory();
  }

  /// Save classification to history automatically
  Future<void> _saveToHistory() async {
    try {
      if (!ApiService.to.isLoggedIn) {
        debugPrint('[ResultController] User not logged in, skipping save');
        return;
      }

      isSaving.value = true;

      final success = await ApiService.to.saveClassification(
        diseaseLabel: result.label,
        confidence: result.confidence,
        allProbabilities: result.allProbabilities,
        imageFile: File(result.imagePath),
      );

      isSaved.value = success;
      debugPrint('[ResultController] History saved: $success');
    } catch (e) {
      debugPrint('[ResultController] Error saving history: $e');
    } finally {
      isSaving.value = false;
    }
  }

  Map<String, String> get diseaseDetails {
    return AppConstants.diseaseInfo[result.label] ?? {};
  }

  String get diseaseName => diseaseDetails['name'] ?? result.label;
  String get diseaseDescription => diseaseDetails['description'] ?? '';
  String get diseaseSymptoms => diseaseDetails['symptoms'] ?? '';
  String get diseaseTreatment => diseaseDetails['treatment'] ?? '';

  File get imageFile => File(result.imagePath);

  int get confidenceColor {
    if (result.isHighConfidence) return 0xFF4CAF50; // Green
    if (result.isMediumConfidence) return 0xFFFF9800; // Orange
    return 0xFFE53935; // Red
  }

  int get diseaseColor {
    switch (result.label) {
      case 'Bacterial leaf blight':
        return 0xFFE57373;
      case 'Brown spot':
        return 0xFFFFB74D;
      case 'Leaf smut':
        return 0xFF7986CB;
      default:
        return 0xFF4CAF50;
    }
  }

  void scanAgain() {
    Get.offNamed(Routes.upload);
  }

  void goHome() {
    Get.offAllNamed(Routes.home);
  }
}
