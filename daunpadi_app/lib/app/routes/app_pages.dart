import 'package:get/get.dart';
import 'app_routes.dart';
import '../modules/splash/splash_binding.dart';
import '../modules/splash/splash_view.dart';
import '../modules/onboarding/onboarding_binding.dart';
import '../modules/onboarding/onboarding_view.dart';
import '../modules/auth/auth_binding.dart';
import '../modules/auth/auth_view.dart';
import '../modules/home/home_binding.dart';
import '../modules/home/home_view.dart';
import '../modules/upload/upload_binding.dart';
import '../modules/upload/upload_view.dart';
import '../modules/result/result_binding.dart';
import '../modules/result/result_view.dart';
import '../modules/history/history_binding.dart';
import '../modules/history/history_view.dart';
import '../modules/history_detail/history_detail_binding.dart';
import '../modules/history_detail/history_detail_view.dart';
import '../modules/realtime_camera/realtime_camera_binding.dart';
import '../modules/realtime_camera/realtime_camera_view.dart';

class AppPages {
  static const initial = Routes.splash;

  static final routes = [
    GetPage(
      name: Routes.splash,
      page: () => const SplashView(),
      binding: SplashBinding(),
      transition: Transition.fadeIn,
    ),
    GetPage(
      name: Routes.onboarding,
      page: () => const OnboardingView(),
      binding: OnboardingBinding(),
      transition: Transition.fadeIn,
    ),
    GetPage(
      name: Routes.auth,
      page: () => const AuthView(),
      binding: AuthBinding(),
      transition: Transition.fadeIn,
    ),
    GetPage(
      name: Routes.home,
      page: () => const HomeView(),
      binding: HomeBinding(),
      transition: Transition.fadeIn,
    ),
    GetPage(
      name: Routes.upload,
      page: () => const UploadView(),
      binding: UploadBinding(),
      transition: Transition.rightToLeft,
    ),
    GetPage(
      name: Routes.result,
      page: () => const ResultView(),
      binding: ResultBinding(),
      transition: Transition.rightToLeft,
    ),
    GetPage(
      name: Routes.history,
      page: () => const HistoryView(),
      binding: HistoryBinding(),
      transition: Transition.rightToLeft,
    ),
    GetPage(
      name: Routes.historyDetail,
      page: () => const HistoryDetailView(),
      binding: HistoryDetailBinding(),
      transition: Transition.rightToLeft,
    ),
    GetPage(
      name: Routes.realtimeCamera,
      page: () => const RealtimeCameraView(),
      binding: RealtimeCameraBinding(),
      transition: Transition.fadeIn,
    ),
  ];
}
