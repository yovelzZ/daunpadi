import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../data/services/storage_service.dart';
import '../../routes/app_routes.dart';

class OnboardingController extends GetxController {
  final pageController = PageController();
  final currentPage = 0.obs;

  final List<OnboardingData> pages = [
    OnboardingData(
      title: 'Selamat Datang',
      subtitle: 'di DaunPadi',
      description:
          'Aplikasi cerdas untuk mendeteksi penyakit pada daun padi menggunakan teknologi AI terkini.',
      icon: Icons.eco_rounded,
      color: const Color(0xFF2E7D32),
    ),
    OnboardingData(
      title: 'Ambil Foto',
      subtitle: 'Daun Padi',
      description:
          'Cukup ambil foto daun padi yang ingin diperiksa menggunakan kamera atau pilih dari galeri.',
      icon: Icons.camera_alt_rounded,
      color: const Color(0xFF43A047),
    ),
    OnboardingData(
      title: 'Deteksi Otomatis',
      subtitle: 'dengan AI',
      description:
          'Teknologi MobileNetV2 CNN akan menganalisis gambar dan mendeteksi jenis penyakit secara akurat.',
      icon: Icons.psychology_rounded,
      color: const Color(0xFF66BB6A),
    ),
    OnboardingData(
      title: 'Hasil Lengkap',
      subtitle: '& Solusi',
      description:
          'Dapatkan hasil diagnosis lengkap beserta informasi gejala dan rekomendasi penanganan.',
      icon: Icons.assignment_turned_in_rounded,
      color: const Color(0xFF81C784),
    ),
  ];

  void nextPage() {
    if (currentPage.value < pages.length - 1) {
      pageController.nextPage(
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeInOut,
      );
    } else {
      completeOnboarding();
    }
  }

  void skipToEnd() {
    completeOnboarding();
  }

  void onPageChanged(int index) {
    currentPage.value = index;
  }

  Future<void> completeOnboarding() async {
    await StorageService.setOnboardingComplete();
    Get.offAllNamed(Routes.auth);
  }

  @override
  void onClose() {
    pageController.dispose();
    super.onClose();
  }
}

class OnboardingData {
  final String title;
  final String subtitle;
  final String description;
  final IconData icon;
  final Color color;

  OnboardingData({
    required this.title,
    required this.subtitle,
    required this.description,
    required this.icon,
    required this.color,
  });
}
