class AppConstants {
  // App Info
  static const String appName = 'DaunPadi';
  static const String appTagline = 'Deteksi Penyakit Daun Padi';
  static const String appVersion = '1.0.0';

  // Model Info
  static const String modelPath = 'assets/models/daun-padi.tflite';
  static const int inputSize = 224;
  static const int numClasses = 3;

  // Disease Labels - HARUS SESUAI URUTAN ALPHABETICAL dari folder training
  // Index 0: Bacterial leaf blight, Index 1: Brown spot, Index 2: Leaf smut
  static const List<String> diseaseLabels = [
    'Bacterial leaf blight',
    'Brown spot',
    'Leaf smut',
  ];

  // Disease Info
  static const Map<String, Map<String, String>> diseaseInfo = {
    'Bacterial leaf blight': {
      'name': 'Bacterial Leaf Blight (Xanthomonas oryzae)',
      'description':
          'Penyakit hawar daun bakteri disebabkan oleh bakteri Xanthomonas oryzae pv. oryzae. Merupakan salah satu penyakit paling merusak pada tanaman padi.',
      'symptoms':
          '• Daun menguning dari ujung ke pangkal\n• Garis kuning sepanjang tulang daun\n• Layu pada daun muda\n• Eksudat bakteri berwarna kuning kecoklatan',
      'treatment':
          '• Gunakan varietas tahan BLB\n• Aplikasi bakterisida tembaga\n• Atur drainase yang baik\n• Hindari luka pada tanaman',
    },
    'Brown spot': {
      'name': 'Brown Spot (Bipolaris oryzae)',
      'description':
          'Penyakit bercak coklat disebabkan oleh jamur Bipolaris oryzae (Cochliobolus miyabeanus). Menyerang daun, biji, dan bagian tanaman lainnya.',
      'symptoms':
          '• Bercak bulat lonjong berwarna coklat\n• Pusat bercak berwarna abu-abu\n• Tepi bercak berwarna coklat tua\n• Bercak dapat bergabung menjadi besar',
      'treatment':
          '• Gunakan benih sehat dan bersertifikat\n• Aplikasi fungisida seperti Mancozeb\n• Pemupukan berimbang\n• Perbaiki drainase sawah',
    },
    'Leaf smut': {
      'name': 'Leaf Smut (Entyloma oryzae)',
      'description':
          'Penyakit gosong daun disebabkan oleh jamur Entyloma oryzae. Biasanya muncul pada kondisi kelembaban tinggi dan suhu rendah.',
      'symptoms':
          '• Bintik-bintik kecil berwarna hitam pada daun\n• Bintik berbentuk bulat atau memanjang\n• Tersebar di permukaan daun\n• Daun mengering pada serangan berat',
      'treatment':
          '• Gunakan varietas tahan\n• Aplikasi fungisida sistemik\n• Kurangi kelembaban berlebih\n• Rotasi tanaman',
    },
  };

  // Shared Preferences Keys
  static const String keyOnboardingComplete = 'onboarding_complete';
  static const String keyLastScan = 'last_scan';

  // Animation Durations
  static const Duration animationFast = Duration(milliseconds: 200);
  static const Duration animationNormal = Duration(milliseconds: 300);
  static const Duration animationSlow = Duration(milliseconds: 500);
}
