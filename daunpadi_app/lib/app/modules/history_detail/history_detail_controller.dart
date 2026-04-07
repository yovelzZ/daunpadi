import 'package:get/get.dart';
import '../../data/models/history_model.dart';
import '../../core/constants/app_constants.dart';

class HistoryDetailController extends GetxController {
  late HistoryModel history;

  @override
  void onInit() {
    super.onInit();
    history = Get.arguments as HistoryModel;
  }

  Map<String, String> get diseaseDetails {
    return AppConstants.diseaseInfo[history.diseaseLabel] ?? {};
  }

  String get diseaseName => diseaseDetails['name'] ?? history.diseaseLabel;
  String get diseaseDescription => diseaseDetails['description'] ?? '';
  String get diseaseSymptoms => diseaseDetails['symptoms'] ?? '';
  String get diseaseTreatment => diseaseDetails['treatment'] ?? '';

  int get confidenceColor {
    if (history.isHighConfidence) return 0xFF4CAF50; // Green
    if (history.isMediumConfidence) return 0xFFFF9800; // Orange
    return 0xFFE53935; // Red
  }

  String get confidenceLevel {
    if (history.isHighConfidence) return 'Tinggi';
    if (history.isMediumConfidence) return 'Sedang';
    return 'Rendah';
  }
}
