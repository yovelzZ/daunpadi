import 'package:intl/intl.dart';

/// Utility class for date/time operations with Jakarta timezone (WIB/UTC+7)
class DateTimeUtils {
  /// Jakarta timezone offset (UTC+7)
  static const jakartaOffset = Duration(hours: 7);

  /// Convert UTC DateTime to Jakarta timezone
  static DateTime toJakarta(DateTime utcDateTime) {
    // If already local, assume it's correct
    if (!utcDateTime.isUtc) {
      return utcDateTime;
    }
    return utcDateTime.add(jakartaOffset);
  }

  /// Format DateTime to Jakarta time with full format
  /// Output: "10 Mar 2026, 14:30 WIB"
  static String formatFull(DateTime dateTime) {
    final jakartaTime = toJakarta(dateTime);
    final months = [
      'Jan',
      'Feb',
      'Mar',
      'Apr',
      'Mei',
      'Jun',
      'Jul',
      'Agu',
      'Sep',
      'Okt',
      'Nov',
      'Des',
    ];
    return '${jakartaTime.day} ${months[jakartaTime.month - 1]} ${jakartaTime.year}, '
        '${jakartaTime.hour.toString().padLeft(2, '0')}:${jakartaTime.minute.toString().padLeft(2, '0')} WIB';
  }

  /// Format DateTime to Jakarta time with time only
  /// Output: "14:30 WIB"
  static String formatTime(DateTime dateTime) {
    final jakartaTime = toJakarta(dateTime);
    return '${jakartaTime.hour.toString().padLeft(2, '0')}:${jakartaTime.minute.toString().padLeft(2, '0')} WIB';
  }

  /// Format DateTime to Jakarta time with date only
  /// Output: "10 Mar 2026"
  static String formatDate(DateTime dateTime) {
    final jakartaTime = toJakarta(dateTime);
    final months = [
      'Jan',
      'Feb',
      'Mar',
      'Apr',
      'Mei',
      'Jun',
      'Jul',
      'Agu',
      'Sep',
      'Okt',
      'Nov',
      'Des',
    ];
    return '${jakartaTime.day} ${months[jakartaTime.month - 1]} ${jakartaTime.year}';
  }

  /// Format DateTime with Indonesian locale and Jakarta timezone
  /// Output: "10 Maret 2026, 14:30 WIB"
  static String formatFullIndonesian(DateTime dateTime) {
    final jakartaTime = toJakarta(dateTime);
    final formatter = DateFormat('dd MMMM yyyy, HH:mm', 'id_ID');
    return '${formatter.format(jakartaTime)} WIB';
  }

  /// Get relative date string (Hari Ini, Kemarin, or date)
  static String getRelativeDate(DateTime dateTime) {
    final jakartaTime = toJakarta(dateTime);
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final yesterday = today.subtract(const Duration(days: 1));
    final itemDate = DateTime(
      jakartaTime.year,
      jakartaTime.month,
      jakartaTime.day,
    );

    if (itemDate == today) {
      return 'Hari Ini';
    } else if (itemDate == yesterday) {
      return 'Kemarin';
    } else {
      return formatDate(dateTime);
    }
  }
}
