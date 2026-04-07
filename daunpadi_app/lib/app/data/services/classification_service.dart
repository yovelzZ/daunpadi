import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:tflite_flutter/tflite_flutter.dart';
import '../../core/constants/app_constants.dart';
import '../../core/utils/image_helper.dart';
import '../models/classification_result.dart';

class ClassificationService {
  Interpreter? _interpreter;
  bool _isInitialized = false;

  bool get isInitialized => _isInitialized;

  /// Initialize the TFLite model
  Future<void> initialize() async {
    if (_isInitialized) return;

    try {
      debugPrint(
        '[ClassificationService] Loading model from: ${AppConstants.modelPath}',
      );
      _interpreter = await Interpreter.fromAsset(AppConstants.modelPath);
      debugPrint('[ClassificationService] Model loaded successfully');
      debugPrint(
        '[ClassificationService] Input shape: ${_interpreter?.getInputTensor(0).shape}',
      );
      debugPrint(
        '[ClassificationService] Output shape: ${_interpreter?.getOutputTensor(0).shape}',
      );
      _isInitialized = true;
    } catch (e) {
      debugPrint('[ClassificationService] Failed to load model: $e');
      throw Exception('Failed to load model: $e');
    }
  }

  /// Classify an image
  Future<ClassificationResult> classifyImage(File imageFile) async {
    if (!_isInitialized || _interpreter == null) {
      await initialize();
    }

    try {
      debugPrint('[ClassificationService] Preprocessing image...');
      // Preprocess image
      final inputData = ImageHelper.preprocessImage(imageFile);
      debugPrint(
        '[ClassificationService] Input data length: ${inputData.length}',
      );

      // Reshape input for model [1, 224, 224, 3]
      final input = inputData.reshape([
        1,
        AppConstants.inputSize,
        AppConstants.inputSize,
        3,
      ]);

      // Prepare output buffer [1, numClasses]
      final output = List.filled(
        1 * AppConstants.numClasses,
        0.0,
      ).reshape([1, AppConstants.numClasses]);

      debugPrint('[ClassificationService] Running inference...');
      // Run inference
      _interpreter!.run(input, output);

      // Get results
      final probabilities = List<double>.from(output[0]);
      debugPrint('[ClassificationService] Raw output: $probabilities');

      // Find max probability and its index
      int maxIndex = 0;
      double maxProb = probabilities[0];
      for (int i = 1; i < probabilities.length; i++) {
        if (probabilities[i] > maxProb) {
          maxProb = probabilities[i];
          maxIndex = i;
        }
      }

      debugPrint(
        '[ClassificationService] Predicted: ${AppConstants.diseaseLabels[maxIndex]} (${(maxProb * 100).toStringAsFixed(1)}%)',
      );

      // Create probability map
      final allProbabilities = <String, double>{};
      for (int i = 0; i < AppConstants.diseaseLabels.length; i++) {
        allProbabilities[AppConstants.diseaseLabels[i]] = probabilities[i];
      }

      return ClassificationResult(
        label: AppConstants.diseaseLabels[maxIndex],
        confidence: maxProb,
        imagePath: imageFile.path,
        timestamp: DateTime.now(),
        allProbabilities: allProbabilities,
      );
    } catch (e) {
      debugPrint('[ClassificationService] Classification failed: $e');
      throw Exception('Classification failed: $e');
    }
  }

  /// Dispose the interpreter
  void dispose() {
    _interpreter?.close();
    _interpreter = null;
    _isInitialized = false;
  }
}
