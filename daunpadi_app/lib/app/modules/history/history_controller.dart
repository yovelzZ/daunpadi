import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../core/utils/date_utils.dart';
import '../../data/models/history_model.dart';
import '../../data/services/api_service.dart';

class HistoryController extends GetxController {
  final RxList<HistoryModel> historyList = <HistoryModel>[].obs;
  final RxBool isLoading = false.obs;
  final RxBool hasError = false.obs;
  final RxString errorMessage = ''.obs;

  ApiService get _apiService => ApiService.to;

  @override
  void onInit() {
    super.onInit();
    loadHistory();
  }

  Future<void> loadHistory() async {
    try {
      isLoading.value = true;
      hasError.value = false;
      errorMessage.value = '';

      final history = await _apiService.getHistory();
      historyList.value = history;
    } catch (e) {
      hasError.value = true;
      errorMessage.value = e.toString().replaceAll('Exception: ', '');
      debugPrint('[HistoryController] Error loading history: $e');
    } finally {
      isLoading.value = false;
    }
  }

  Future<void> deleteItem(String historyId) async {
    final success = await _apiService.deleteHistory(historyId);

    if (success) {
      historyList.removeWhere((item) => item.id == historyId);
      Get.snackbar(
        'Berhasil',
        'Riwayat berhasil dihapus',
        snackPosition: SnackPosition.BOTTOM,
        backgroundColor: Colors.green,
        colorText: Colors.white,
        margin: const EdgeInsets.all(16),
        borderRadius: 12,
      );
    } else {
      Get.snackbar(
        'Gagal',
        'Gagal menghapus riwayat',
        snackPosition: SnackPosition.BOTTOM,
        backgroundColor: Colors.red,
        colorText: Colors.white,
        margin: const EdgeInsets.all(16),
        borderRadius: 12,
      );
    }
  }

  Future<void> clearAllHistory() async {
    final confirmed = await Get.dialog<bool>(
      AlertDialog(
        title: const Text('Hapus Semua Riwayat?'),
        content: const Text(
          'Semua riwayat klasifikasi akan dihapus secara permanen.',
        ),
        actions: [
          TextButton(
            onPressed: () => Get.back(result: false),
            child: const Text('Batal'),
          ),
          TextButton(
            onPressed: () => Get.back(result: true),
            style: TextButton.styleFrom(foregroundColor: Colors.red),
            child: const Text('Hapus'),
          ),
        ],
      ),
    );

    if (confirmed == true) {
      final success = await _apiService.clearAllHistory();

      if (success) {
        historyList.clear();
        Get.snackbar(
          'Berhasil',
          'Semua riwayat berhasil dihapus',
          snackPosition: SnackPosition.BOTTOM,
          backgroundColor: Colors.green,
          colorText: Colors.white,
          margin: const EdgeInsets.all(16),
          borderRadius: 12,
        );
      } else {
        Get.snackbar(
          'Gagal',
          'Gagal menghapus riwayat',
          snackPosition: SnackPosition.BOTTOM,
          backgroundColor: Colors.red,
          colorText: Colors.white,
          margin: const EdgeInsets.all(16),
          borderRadius: 12,
        );
      }
    }
  }

  Map<String, List<HistoryModel>> get groupedHistory {
    final Map<String, List<HistoryModel>> grouped = {};

    for (final item in historyList) {
      final date = _formatDate(item.createdAt);
      if (grouped.containsKey(date)) {
        grouped[date]!.add(item);
      } else {
        grouped[date] = [item];
      }
    }

    return grouped;
  }

  String _formatDate(DateTime date) {
    return DateTimeUtils.getRelativeDate(date);
  }
}
