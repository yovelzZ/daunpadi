import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:get/get.dart';
import 'package:camera/camera.dart';
import '../../data/services/classification_service.dart';
import '../../data/models/classification_result.dart';
import '../../routes/app_routes.dart';
import 'package:path_provider/path_provider.dart';

class RealtimeCameraController extends GetxController {
  CameraController? cameraController;
  final ClassificationService _classificationService = ClassificationService();

  final RxBool isInitialized = false.obs;
  final RxBool isProcessing = false.obs;
  final RxBool isFlashOn = false.obs;
  final RxString currentLabel = ''.obs;
  final RxDouble currentConfidence = 0.0.obs;
  final RxMap<String, double> allProbabilities = <String, double>{}.obs;
  final RxBool showResults = false.obs;

  Timer? _classificationTimer;
  bool _isClassifying = false;

  @override
  void onInit() {
    super.onInit();
    _initializeCamera();
    _initializeModel();
  }

  @override
  void onClose() {
    _classificationTimer?.cancel();
    cameraController?.dispose();
    super.onClose();
  }

  Future<void> _initializeCamera() async {
    try {
      final cameras = await availableCameras();
      if (cameras.isEmpty) {
        Get.snackbar(
          'Error',
          'Tidak ada kamera yang tersedia',
          snackPosition: SnackPosition.BOTTOM,
          backgroundColor: Colors.red,
          colorText: Colors.white,
        );
        return;
      }

      // Use back camera
      final backCamera = cameras.firstWhere(
        (camera) => camera.lensDirection == CameraLensDirection.back,
        orElse: () => cameras.first,
      );

      cameraController = CameraController(
        backCamera,
        ResolutionPreset.medium, // Medium for good quality capture
        enableAudio: false,
        imageFormatGroup: ImageFormatGroup.jpeg,
      );

      await cameraController!.initialize();
      isInitialized.value = true;

      // Start realtime classification
      _startRealtimeClassification();
    } catch (e) {
      debugPrint('[RealtimeCamera] Error initializing camera: $e');
      Get.snackbar(
        'Error',
        'Gagal menginisialisasi kamera: $e',
        snackPosition: SnackPosition.BOTTOM,
        backgroundColor: Colors.red,
        colorText: Colors.white,
      );
    }
  }

  Future<void> _initializeModel() async {
    try {
      await _classificationService.initialize();
    } catch (e) {
      debugPrint('[RealtimeCamera] Error initializing model: $e');
    }
  }

  void _startRealtimeClassification() {
    // Classify every 1.5 seconds for smoother experience and less battery drain
    _classificationTimer = Timer.periodic(
      const Duration(milliseconds: 1500),
      (_) => _classifyCurrentFrame(),
    );
  }

  Future<void> _classifyCurrentFrame() async {
    if (_isClassifying ||
        cameraController == null ||
        !cameraController!.value.isInitialized) {
      return;
    }

    _isClassifying = true;

    try {
      // Capture image from camera
      final XFile imageFile = await cameraController!.takePicture();
      final File file = File(imageFile.path);

      // Classify
      final result = await _classificationService.classifyImage(file);

      // Update UI
      currentLabel.value = result.label;
      currentConfidence.value = result.confidence;
      allProbabilities.value = result.allProbabilities;
      showResults.value = true;

      // Delete temp file
      if (await file.exists()) {
        await file.delete();
      }
    } catch (e) {
      debugPrint('[RealtimeCamera] Classification error: $e');
    } finally {
      _isClassifying = false;
    }
  }

  void toggleFlash() async {
    if (cameraController == null) return;

    try {
      if (isFlashOn.value) {
        await cameraController!.setFlashMode(FlashMode.off);
      } else {
        await cameraController!.setFlashMode(FlashMode.torch);
      }
      isFlashOn.value = !isFlashOn.value;
    } catch (e) {
      debugPrint('[RealtimeCamera] Flash error: $e');
    }
  }

  Future<void> captureAndAnalyze() async {
    if (cameraController == null || !cameraController!.value.isInitialized) {
      return;
    }

    try {
      isProcessing.value = true;

      // Stop realtime classification
      _classificationTimer?.cancel();

      // Capture high quality image
      final XFile imageFile = await cameraController!.takePicture();

      // Turn off flash
      if (isFlashOn.value) {
        await cameraController!.setFlashMode(FlashMode.off);
        isFlashOn.value = false;
      }

      // Save to permanent location
      final Directory appDir = await getApplicationDocumentsDirectory();
      final String fileName =
          'capture_${DateTime.now().millisecondsSinceEpoch}.jpg';
      final String savedPath = '${appDir.path}/$fileName';
      await File(imageFile.path).copy(savedPath);

      // Classify the image
      final File savedFile = File(savedPath);
      final ClassificationResult classificationResult =
          await _classificationService.classifyImage(savedFile);

      // Create result with saved path
      final result = ClassificationResult(
        label: classificationResult.label,
        confidence: classificationResult.confidence,
        imagePath: savedPath,
        timestamp: DateTime.now(),
        allProbabilities: classificationResult.allProbabilities,
      );

      // Navigate to result with ClassificationResult
      Get.offNamed(Routes.result, arguments: result);
    } catch (e) {
      debugPrint('[RealtimeCamera] Capture error: $e');
      Get.snackbar(
        'Error',
        'Gagal mengambil gambar: $e',
        snackPosition: SnackPosition.BOTTOM,
        backgroundColor: Colors.red,
        colorText: Colors.white,
      );
      // Restart classification if error
      _startRealtimeClassification();
    } finally {
      isProcessing.value = false;
    }
  }

  String getDiseaseName(String label) {
    switch (label.toLowerCase()) {
      case 'bacterial leaf blight':
        return 'Bacterial Leaf Blight';
      case 'brown spot':
        return 'Brown Spot';
      case 'leaf smut':
        return 'Leaf Smut';
      default:
        return label;
    }
  }

  Color getConfidenceColor(double confidence) {
    if (confidence >= 0.8) return Colors.green;
    if (confidence >= 0.5) return Colors.orange;
    return Colors.red;
  }
}
