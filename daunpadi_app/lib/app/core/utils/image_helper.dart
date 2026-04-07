import 'dart:io';
import 'dart:typed_data';
import 'package:flutter/foundation.dart';
import 'package:image/image.dart' as img;
import '../constants/app_constants.dart';

class ImageHelper {
  /// Preprocess image for model input
  static Float32List preprocessImage(File imageFile) {
    debugPrint('[ImageHelper] Processing image: ${imageFile.path}');

    // Read image
    final bytes = imageFile.readAsBytesSync();
    debugPrint('[ImageHelper] Image bytes: ${bytes.length}');

    final image = img.decodeImage(bytes);

    if (image == null) {
      throw Exception('Failed to decode image');
    }

    debugPrint('[ImageHelper] Original size: ${image.width}x${image.height}');

    // Resize to model input size
    final resized = img.copyResize(
      image,
      width: AppConstants.inputSize,
      height: AppConstants.inputSize,
      interpolation: img.Interpolation.linear,
    );

    debugPrint('[ImageHelper] Resized to: ${resized.width}x${resized.height}');

    // Convert to float array and normalize (RGB order, values 0-1)
    final float32List = Float32List(
      1 * AppConstants.inputSize * AppConstants.inputSize * 3,
    );
    int index = 0;

    for (int y = 0; y < AppConstants.inputSize; y++) {
      for (int x = 0; x < AppConstants.inputSize; x++) {
        final pixel = resized.getPixel(x, y);
        // Normalize to 0-1 range (same as rescale=1.0/255 in training)
        float32List[index++] = pixel.r.toDouble() / 255.0;
        float32List[index++] = pixel.g.toDouble() / 255.0;
        float32List[index++] = pixel.b.toDouble() / 255.0;
      }
    }

    debugPrint('[ImageHelper] Preprocessed ${float32List.length} values');
    debugPrint(
      '[ImageHelper] Sample values (first 6): ${float32List.sublist(0, 6).map((v) => v.toStringAsFixed(3)).toList()}',
    );

    return float32List;
  }

  /// Get image dimensions
  static Map<String, int>? getImageDimensions(File imageFile) {
    try {
      final bytes = imageFile.readAsBytesSync();
      final image = img.decodeImage(bytes);

      if (image != null) {
        return {'width': image.width, 'height': image.height};
      }
    } catch (e) {
      return null;
    }
    return null;
  }
}
