import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:timezone/timezone.dart' as tz;
import 'package:timezone/data/latest_all.dart' as tz_data;

class NotificationService {
  static final FlutterLocalNotificationsPlugin _plugin =
      FlutterLocalNotificationsPlugin();
  static bool _initialized = false;

  static Future<void> initialize() async {
    if (_initialized) return;

    tz_data.initializeTimeZones();
    tz.setLocalLocation(tz.getLocation('Asia/Seoul'));

    const androidSettings =
        AndroidInitializationSettings('@mipmap/ic_launcher');
    const iosSettings = DarwinInitializationSettings(
      requestAlertPermission: false,
      requestBadgePermission: false,
      requestSoundPermission: false,
    );

    await _plugin.initialize(
      const InitializationSettings(android: androidSettings, iOS: iosSettings),
    );
    _initialized = true;
  }

  static Future<void> requestPermissions() async {
    if (!_initialized) await initialize();

    final android = _plugin.resolvePlatformSpecificImplementation<
        AndroidFlutterLocalNotificationsPlugin>();
    await android?.requestNotificationsPermission();
    // Android 14+는 정확한 알람 권한이 기본 거부 → 설정 화면으로 허용 요청
    if (android != null &&
        (await android.canScheduleExactNotifications() ?? true) == false) {
      await android.requestExactAlarmsPermission();
    }

    final ios = _plugin.resolvePlatformSpecificImplementation<
        IOSFlutterLocalNotificationsPlugin>();
    await ios?.requestPermissions(alert: true, badge: true, sound: true);
  }

  static Future<void> scheduleMedicationReminder({
    required int scheduleId,
    required String drugName,
    required String scheduledTime,
    String? mealTiming,
  }) async {
    if (!_initialized) await initialize();

    final parts = scheduledTime.split(':');
    final hour = int.tryParse(parts[0]) ?? 8;
    final minute = parts.length > 1 ? (int.tryParse(parts[1]) ?? 0) : 0;

    final now = tz.TZDateTime.now(tz.local);
    var scheduled =
        tz.TZDateTime(tz.local, now.year, now.month, now.day, hour, minute);
    if (scheduled.isBefore(now)) {
      scheduled = scheduled.add(const Duration(days: 1));
    }

    final mealNote = mealTiming != null ? ' ($mealTiming)' : '';

    // 정확한 알람 권한이 없으면 약간 지연될 수 있는 일반 알람으로 예약
    final android = _plugin.resolvePlatformSpecificImplementation<
        AndroidFlutterLocalNotificationsPlugin>();
    final canExact = await android?.canScheduleExactNotifications() ?? true;

    await _plugin.zonedSchedule(
      scheduleId,
      '💊 복약 알림',
      '$drugName 복용 시간입니다$mealNote',
      scheduled,
      const NotificationDetails(
        android: AndroidNotificationDetails(
          'pillmate_reminders',
          '복약 알림',
          channelDescription: 'PillMate 복약 시간 알림',
          importance: Importance.high,
          priority: Priority.high,
          icon: '@mipmap/ic_launcher',
          playSound: true,
          enableVibration: true,
        ),
        iOS: DarwinNotificationDetails(
          presentAlert: true,
          presentBadge: true,
          presentSound: true,
        ),
      ),
      uiLocalNotificationDateInterpretation:
          UILocalNotificationDateInterpretation.absoluteTime,
      androidScheduleMode: canExact
          ? AndroidScheduleMode.exactAllowWhileIdle
          : AndroidScheduleMode.inexactAllowWhileIdle,
      matchDateTimeComponents: DateTimeComponents.time,
    );
  }

  static Future<void> cancelReminder(int scheduleId) async {
    await _plugin.cancel(scheduleId);
  }

  /// 기존 예약된 알림을 모두 취소하고 서버 스케줄 목록으로 재예약
  static Future<void> rescheduleAll(
      List<Map<String, dynamic>> schedules) async {
    if (!_initialized) await initialize();
    await _plugin.cancelAll();

    for (final s in schedules) {
      final id = s['id'] as int?;
      final scheduledTime = s['scheduled_time']?.toString();
      final userMed = s['user_medication'] as Map<String, dynamic>?;
      final med = userMed?['medication'] as Map<String, dynamic>?;
      final drugName = med?['drug_name']?.toString() ?? '약';
      final mealTiming = s['meal_timing']?.toString();
      final enabled = s['enabled'] as bool? ?? true;
      final alarmEnabled = s['alarm_enabled'] as bool? ?? true;

      if (id != null && scheduledTime != null && enabled && alarmEnabled) {
        await scheduleMedicationReminder(
          scheduleId: id,
          drugName: drugName,
          scheduledTime: scheduledTime,
          mealTiming: mealTiming,
        );
      }
    }
  }
}
