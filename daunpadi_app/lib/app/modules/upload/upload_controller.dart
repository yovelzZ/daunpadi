import 'dart:io';
import 'package:flutter/material.dart';
import 'package:get/get.dart';
import 'package:image_picker/image_picker.dart';
import '../../data/services/classification_service.dart';
import '../../routes/app_routes.dart';

class UploadController extends GetxController {
  final ImagePicker _picker = ImagePicker();
  final ClassificationService _classificationService = ClassificationService();

  final Rx<File?> selectedImage = Rx<File?>(null);
  final isLoading = false.obs;
  final isAnalyzing = false.obs;
  final errorMessage = ''.obs;

  @override
  void onInit() {
    super.onInit();
    _initializeService();
  }

  Future<void> _initializeService() async {
    try {
      await _classificationService.initialize();
    } catch (e) {
      errorMessage.value = 'Gagal memuat model AI: $e';
    }
  }

  Future<void> pickImageFromCamera() async {
    try {
      isLoading.value = true;
      errorMessage.value = '';

      final XFile? image = await _picker.pickImage(
        source: ImageSource.camera,
        maxWidth: 1024,
        maxHeight: 1024,
        imageQuality: 85,
      );

      if (image != null) {
        selectedImage.value = File(image.path);
      }
    } catch (e) {
      errorMessage.value = 'Gagal mengambil foto: $e';
    } finally {
      isLoading.value = false;
    }
  }

  Future<void> pickImageFromGallery() async {
    try {
      isLoading.value = true;
      errorMessage.value = '';

      final XFile? image = await _picker.pickImage(
        source: ImageSource.gallery,
        maxWidth: 1024,
        maxHeight: 1024,
        imageQuality: 85,
      );

      if (image != null) {
        selectedImage.value = File(image.path);
      }
    } catch (e) {
      errorMessage.value = 'Gagal memilih gambar: $e';
    } finally {
      isLoading.value = false;
    }
  }

  void clearImage() {
    selectedImage.value = null;
    errorMessage.value = '';
  }

  Future<void> analyzeImage() async {
    if (selectedImage.value == null) {
      errorMessage.value = 'Pilih gambar terlebih dahulu';
      return;
    }

    try {
      isAnalyzing.value = true;
      errorMessage.value = '';

      final result = await _classificationService.classifyImage(
        selectedImage.value!,
      );

      Get.toNamed(Routes.result, arguments: result);
    } catch (e) {
      errorMessage.value = 'Gagal menganalisis gambar: $e';
      Get.snackbar(
        'Error',
        errorMessage.value,
        backgroundColor: Colors.red.shade100,
        colorText: Colors.red.shade900,
        snackPosition: SnackPosition.BOTTOM,
      );
    } finally {
      isAnalyzing.value = false;
    }
  }

  @override
  void onClose() {
    _classificationService.dispose();
    super.onClose();
  }
}
