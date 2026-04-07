class HistoryModel {
  final String id;
  final String userId;
  final String diseaseLabel;
  final double confidence;
  final String? imageUrl;
  final Map<String, double> allProbabilities;
  final DateTime createdAt;

  HistoryModel({
    required this.id,
    required this.userId,
    required this.diseaseLabel,
    required this.confidence,
    this.imageUrl,
    required this.allProbabilities,
    required this.createdAt,
  });

  factory HistoryModel.fromJson(Map<String, dynamic> json) {
    Map<String, double> probabilities = {};
    if (json['all_probabilities'] != null) {
      final probs = json['all_probabilities'] as Map<String, dynamic>;
      probs.forEach((key, value) {
        probabilities[key] = (value as num).toDouble();
      });
    }

    return HistoryModel(
      id: json['id']?.toString() ?? '',
      userId: json['user_id']?.toString() ?? '',
      diseaseLabel: json['disease_label'] ?? '',
      confidence: (json['confidence'] as num?)?.toDouble() ?? 0.0,
      imageUrl: json['image_url'],
      allProbabilities: probabilities,
      // Server sends UTC time, parse as UTC
      createdAt: json['created_at'] != null
          ? DateTime.parse('${json['created_at']}Z')
          : DateTime.now().toUtc(),
    );
  }

  Map<String, dynamic> toInsertJson() {
    return {
      'user_id': userId,
      'disease_label': diseaseLabel,
      'confidence': confidence,
      'image_url': imageUrl,
      'all_probabilities': allProbabilities,
    };
  }

  String get confidencePercentage =>
      '${(confidence * 100).toStringAsFixed(1)}%';

  bool get isHighConfidence => confidence >= 0.8;
  bool get isMediumConfidence => confidence >= 0.5 && confidence < 0.8;
  bool get isLowConfidence => confidence < 0.5;

  int get diseaseColor {
    switch (diseaseLabel) {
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
}
