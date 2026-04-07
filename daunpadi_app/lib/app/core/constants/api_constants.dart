/// API configuration constants
class ApiConstants {
  ApiConstants._();

  // Base URL - Change this to your server IP when testing on physical device
  // For Android emulator: 10.0.2.2
  // For iOS simulator: localhost
  // For physical device: your computer's IP address (e.g., 192.168.1.100)
  static const String baseUrl = 'https://nontraveling-scottie-improvably.ngrok-free.dev';

  // Alternative URLs for different environments
  static const String localEmulatorUrl =
      'https://nontraveling-scottie-improvably.ngrok-free.dev'; // Android emulator
  static const String localIosUrl = 'https://nontraveling-scottie-improvably.ngrok-free.dev'; // iOS simulator
  static const String localDeviceUrl =
      'https://nontraveling-scottie-improvably.ngrok-free.dev'; // Physical device

  // API Endpoints
  static const String apiPrefix = '/api';

  // Auth endpoints
  static const String authLogin = '$apiPrefix/auth/login';
  static const String authRegister = '$apiPrefix/auth/register';
  static const String authRefresh = '$apiPrefix/auth/refresh';
  static const String authMe = '$apiPrefix/auth/me';
  static const String authUpdateProfile = '$apiPrefix/auth/update-profile';
  static const String authChangePassword = '$apiPrefix/auth/change-password';
  static const String authGoogle = '$apiPrefix/auth/google';

  // History endpoints
  static const String history = '$apiPrefix/history';
  static const String historyClear = '$apiPrefix/history/clear';

  // Upload endpoints
  static const String uploadImage = '$apiPrefix/upload/image';
  static const String getImage = '$apiPrefix/upload/images';

  // Health check
  static const String health = '$apiPrefix/health';
}
