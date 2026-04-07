class OnboardingItem {
  final String title;
  final String description;
  final String imagePath;
  final String? lottieAnimation;

  OnboardingItem({
    required this.title,
    required this.description,
    required this.imagePath,
    this.lottieAnimation,
  });
}
