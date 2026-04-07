/// Supabase Configuration Constants
/// PENTING: Ganti dengan kredensial Supabase Anda sendiri
class SupabaseConstants {
  // TODO: Ganti dengan URL dan Anon Key dari Supabase Dashboard Anda
  static const String supabaseUrl = 'https://mjlrligfcowhnckjwqzs.supabase.co';
  static const String supabaseAnonKey = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1qbHJsaWdmY293aG5ja2p3cXpzIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzE4MTQyNTEsImV4cCI6MjA4NzM5MDI1MX0.KIOvqPeZfHr5g6fsjqn46JCuaTJftQp4WHOnQ6vifAc';

  // Table names
  static const String historyTable = 'classification_history';
  static const String usersTable = 'profiles';

  // Storage bucket
  static const String imageBucket = 'classification-images';

  // Google OAuth
  // TODO: Ganti dengan Web Client ID dari Google Cloud Console
  static const String googleWebClientId = '1062281696775-0oiinno8dgd260o1445jbe5t14tvd1s1.apps.googleusercontent.com';
  static const String googleIOSClientId =
      'YOUR_GOOGLE_IOS_CLIENT_ID'; // Opsional untuk iOS
}
