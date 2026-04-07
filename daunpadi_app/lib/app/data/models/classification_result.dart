class ClassificationResult {
  final String label;
  final double confidence;
  final String imagePath;
  final DateTime timestamp;
  final Map<String, double> allProbabilities;

  ClassificationResult({
    required this.label,
    required this.confidence,
    required this.imagePath,
    required this.timestamp,
    required this.allProbabilities,
  });

  String get confidencePercentage =>
      '${(confidence * 100).toStringAsFixed(1)}%';

  bool get isHighConfidence => confidence >= 0.8;
  bool get isMediumConfidence => confidence >= 0.5 && confidence < 0.8;
  bool get isLowConfidence => confidence < 0.5;

  String get confidenceLevel {
    if (isHighConfidence) return 'Tinggi';
    if (isMediumConfidence) return 'Sedang';
    return 'Rendah';
  }

  Map<String, dynamic> toJson() {
    return {
      'label': label,
      'confidence': confidence,
      'imagePath': imagePath,
      'timestamp': timestamp.toIso8601String(),
      'allProbabilities': allProbabilities,
    };
  }

  factory ClassificationResult.fromJson(Map<String, dynamic> json) {
    return ClassificationResult(
      label: json['label'],
      confidence: json['confidence'],
      imagePath: json['imagePath'],
      timestamp: DateTime.parse(json['timestamp']),
      allProbabilities: Map<String, double>.from(json['allProbabilities']),
    );
  }
}
