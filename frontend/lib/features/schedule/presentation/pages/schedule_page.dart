import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/network/api_client.dart';
import 'package:pillmate_flutter/core/notifications/notification_service.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'package:intl/intl.dart';
import 'package:pillmate_flutter/features/schedule/presentation/pages/calendar_page.dart';
import 'package:pillmate_flutter/features/schedule/presentation/pages/add_medication_page.dart';

class SchedulePage extends StatefulWidget {
  final int userId;

  const SchedulePage({super.key, required this.userId});

  @override
  State<SchedulePage> createState() => _SchedulePageState();
}

class _SchedulePageState extends State<SchedulePage> {
  final ApiClient _apiClient = ApiClient();
  List<dynamic> _schedules = [];
  bool _isLoading = true;
  DateTime _selectedDate = DateTime.now();

  @override
  void initState() {
    super.initState();
    _fetchSchedules();
  }

  Future<void> _fetchSchedules() async {
    setState(() => _isLoading = true);
    try {
      final response = await _apiClient.get(
        '/users/${widget.userId}/today-medications',
        queryParameters: {
          'target_date': DateFormat('yyyy-MM-dd').format(_selectedDate),
        },
      );
      final rawSchedules = response.data is List ? response.data as List : [];
      final normalizedSchedules = rawSchedules.map(_normalizeSchedule).toList();

      if (normalizedSchedules.isNotEmpty) {
        if (!mounted) return;
        setState(() {
          _schedules = normalizedSchedules;
          _isLoading = false;
        });
        return;
      }

      final medsResponse =
          await _apiClient.get('/users/${widget.userId}/medications');
      final rawMedications =
          medsResponse.data is List ? medsResponse.data as List : [];
      if (!mounted) return;
      setState(() {
        _schedules =
            rawMedications.map(_normalizeRegisteredMedication).toList();
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(const SnackBar(content: Text("일정을 불러오는 데 실패했습니다.")));
      }
    }
  }

  Map<String, dynamic> _normalizeSchedule(dynamic raw) {
    // 1. 서버 응답이 { "schedule": {...}, "status": "..." } 구조이므로
    // 먼저 데이터 객체를 추출합니다.
    final data = raw as Map<String, dynamic>;
    final schedule = data['schedule'] as Map<String, dynamic>;
    final status = data['status']?.toString() ?? 'scheduled'; // 서버가 보내주는 상태값

    final userMedication = schedule['user_medication'] as Map<String, dynamic>?;
    final medication = userMedication?['medication'] as Map<String, dynamic>?;

    final String slot = schedule['time_of_day']?.toString() ?? 'morning';
    final String scheduledTimeRaw =
        schedule['scheduled_time']?.toString() ?? '08:00:00';
    final String formattedTime = scheduledTimeRaw.split('.').first;

    return {
      'slot': slot,
      'item_code': medication?['item_seq']?.toString() ??
          userMedication?['id']?.toString() ??
          schedule['id']?.toString() ??
          '',
      'item_name': medication?['drug_name']?.toString() ?? '이름 없음',
      'intake_time': formattedTime,
      'dosage': userMedication?['dosage']?.toString() ?? '1정',
      'meal_timing': schedule['meal_timing']?.toString() ?? '식후',
      // 2. 하드코딩된 'Pending' 대신 서버에서 계산된 status 값을 사용합니다.
      'status': status,
      'user_medication_id': userMedication?['id'],
      'schedule_id': schedule['id'],
      'alarm_enabled': schedule['alarm_enabled'] as bool? ?? true,
    };
  }

  Map<String, dynamic> _normalizeRegisteredMedication(dynamic raw) {
    final data = raw as Map<String, dynamic>;
    final medication = data['medication'] as Map<String, dynamic>?;

    return {
      'slot': 'unscheduled',
      'item_code':
          medication?['item_seq']?.toString() ?? data['id']?.toString() ?? '',
      'item_name': medication?['drug_name']?.toString() ?? '이름 없음',
      'intake_time': '일정 미설정',
      'dosage': data['dosage']?.toString() ?? '1정',
      'meal_timing': data['frequency']?.toString() ?? '등록됨',
      'status': 'scheduled',
      'user_medication_id': data['id'],
      'schedule_id': null,
    };
  }

  Future<void> _toggleMedication(Map<String, dynamic> item) async {
    final scheduleId = item['schedule_id'];
    if (scheduleId == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("먼저 복약 시간을 등록해주세요.")),
      );
      return;
    }

    final previousStatus = item['status']?.toString() ?? 'scheduled';
    final nextStatus = previousStatus == "taken" ? "scheduled" : "taken";

    // 1. Optimistic UI Update: 서버 응답 전 즉시 UI 반영
    setState(() {
      final index = _schedules.indexWhere(
        (s) => s['schedule_id'] == scheduleId,
      );
      if (index != -1) {
        _schedules[index]['status'] = nextStatus;
      }
    });

    // 2. 서버 연동
    try {
      await _apiClient.post(
        '/users/${widget.userId}/today-medications/$scheduleId/status',
        queryParameters: {
          'target_date': DateFormat('yyyy-MM-dd').format(_selectedDate),
        },
        data: {'status': nextStatus},
      );
    } catch (e) {
      // 3. 에러 발생 시 원래 상태로 복구
      _fetchSchedules();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("상태 업데이트에 실패했습니다.")),
        );
      }
    }
  }

  // 🔔 알람 켜기/끄기: 복약 일정과 기록은 유지하고 알림만 on/off
  Future<void> _toggleAlarm(Map<String, dynamic> item) async {
    final scheduleId = item['schedule_id'] as int?;
    if (scheduleId == null) return;

    final previous = item['alarm_enabled'] as bool? ?? true;
    final next = !previous;
    setState(() => item['alarm_enabled'] = next);

    try {
      await _apiClient.patch(
        '/users/${widget.userId}/medication-schedules/$scheduleId',
        data: {'alarm_enabled': next},
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => item['alarm_enabled'] = previous);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("알람 설정 변경에 실패했습니다.")),
      );
      return;
    }

    // 서버 저장은 성공했으므로 기기 알림 예약 실패는 UI를 되돌리지 않음
    // (다음 대시보드 진입 시 rescheduleAll로 다시 맞춰짐)
    try {
      if (next) {
        await NotificationService.scheduleMedicationReminder(
          scheduleId: scheduleId,
          drugName: item['item_name']?.toString() ?? '약',
          scheduledTime: item['intake_time']?.toString() ?? '08:00:00',
          mealTiming: item['meal_timing']?.toString(),
        );
      } else {
        await NotificationService.cancelReminder(scheduleId);
      }
    } catch (e) {
      debugPrint('기기 알림 예약 변경 실패: $e');
    }

    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(next ? "복약 알람을 켰습니다." : "복약 알람을 껐습니다."),
          duration: const Duration(seconds: 1),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.backgroundSlate,
      body: SafeArea(
        child: Column(
          children: [
            _buildHeader(),
            _buildCalendarStrip(),
            Expanded(
              child: _isLoading
                  ? const Center(
                      child: CircularProgressIndicator(
                          color: AppTheme.primaryBlue))
                  : _buildScheduleTimeline(),
            ),
          ],
        ),
      ),
// SchedulePage 내의 build 메서드 안
      floatingActionButton: FloatingActionButton(
        onPressed: () {
          // AddMedicationPage로 화면 이동
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (context) => AddMedicationPage(userId: widget.userId),
            ),
          ).then((value) {
            // 등록 페이지에서 돌아왔을 때 스케줄 목록을 새로고침
            _fetchSchedules();
          });
        },
        backgroundColor: AppTheme.primaryBlue,
        child: const Icon(LucideIcons.plus, color: Colors.white),
      ),
    );
  }

  Widget _buildHeader() {
    return Padding(
      padding: const EdgeInsets.all(20.0),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(DateFormat('MMMM yyyy').format(_selectedDate).toUpperCase(),
                  style: const TextStyle(
                      color: Colors.grey,
                      fontWeight: FontWeight.bold,
                      fontSize: 12)),
              const Text("복약 알림",
                  style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
            ],
          ),
          TextButton.icon(
            onPressed: () => Navigator.push(
                context,
                MaterialPageRoute(
                    builder: (context) => CalendarPage(userId: widget.userId))), // 페이지 이동
            icon: const Icon(LucideIcons.calendar,
                size: 18, color: AppTheme.primaryBlue),
            label: const Text("CALENDAR VIEW",
                style: TextStyle(
                    color: AppTheme.primaryBlue,
                    fontWeight: FontWeight.bold,
                    fontSize: 12)),
            style: TextButton.styleFrom(
                backgroundColor: AppTheme.secondaryBlue,
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(10))),
          ),
        ],
      ),
    );
  }

  Widget _buildCalendarStrip() {
    return Container(
      height: 90,
      margin: const EdgeInsets.only(bottom: 10),
      child: ListView.builder(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: 10),
        itemCount: 7,
        itemBuilder: (context, index) {
          final date = DateTime.now().add(
            Duration(days: index - DateTime.now().weekday + 1),
          );
          final isSelected = date.year == _selectedDate.year &&
              date.month == _selectedDate.month &&
              date.day == _selectedDate.day;

          return GestureDetector(
            onTap: () {
              setState(() => _selectedDate = date);
              _fetchSchedules();
            },
            child: Container(
              width: 55,
              margin: const EdgeInsets.symmetric(horizontal: 5),
              decoration: BoxDecoration(
                color: isSelected ? AppTheme.primaryBlue : Colors.white,
                borderRadius: BorderRadius.circular(15),
                boxShadow: [
                  if (isSelected)
                    BoxShadow(
                      color: AppTheme.primaryBlue.withOpacity(0.3),
                      blurRadius: 10,
                      offset: const Offset(0, 5),
                    ),
                ],
              ),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    DateFormat('E').format(date).toUpperCase(),
                    style: TextStyle(
                      color: isSelected ? Colors.white70 : Colors.grey,
                      fontSize: 10,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    date.day.toString(),
                    style: TextStyle(
                      color: isSelected ? Colors.white : Colors.black,
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildScheduleTimeline() {
    if (_schedules.isEmpty) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(LucideIcons.calendarX2, size: 64, color: Colors.grey[300]),
            const SizedBox(height: 16),
            const Text(
              "등록된 복약 일정이 없습니다.",
              style: TextStyle(color: Colors.grey),
            ),
          ],
        ),
      );
    }

    // Grouping by slot
    final Map<String, List<dynamic>> grouped = {
      "morning": [],
      "afternoon": [],
      "lunch": [],
      "evening": [],
      "dinner": [],
      "night": [],
      "bedtime": [],
      "unscheduled": [],
    };

    for (var s in _schedules) {
      if (grouped.containsKey(s['slot'])) {
        grouped[s['slot']]!.add(s);
      }
    }

    return ListView(
      padding: const EdgeInsets.symmetric(horizontal: 20),
      children: [
        if (grouped["morning"]!.isNotEmpty)
          _buildTimeSection("☀️ MORNING", "06:00 - 10:00", grouped["morning"]!),
        if (grouped["afternoon"]!.isNotEmpty)
          _buildTimeSection("🍴 LUNCH", "11:00 - 14:00", grouped["afternoon"]!),
        if (grouped["lunch"]!.isNotEmpty)
          _buildTimeSection("🍴 LUNCH", "11:00 - 14:00", grouped["lunch"]!),
        if (grouped["evening"]!.isNotEmpty)
          _buildTimeSection("🌙 DINNER", "18:00 - 21:00", grouped["evening"]!),
        if (grouped["dinner"]!.isNotEmpty)
          _buildTimeSection("🌙 DINNER", "18:00 - 21:00", grouped["dinner"]!),
        if (grouped["night"]!.isNotEmpty)
          _buildTimeSection("🛌 BEDTIME", "22:00 - 01:00", grouped["night"]!),
        if (grouped["bedtime"]!.isNotEmpty)
          _buildTimeSection("🛌 BEDTIME", "22:00 - 01:00", grouped["bedtime"]!),
        if (grouped["unscheduled"]!.isNotEmpty)
          _buildTimeSection("등록된 약", "복약 시간 미설정", grouped["unscheduled"]!),
        const SizedBox(height: 80),
      ],
    );
  }

  Widget _buildTimeSection(
    String title,
    String timeRange,
    List<dynamic> items,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 15),
          child: Row(
            children: [
              Text(
                title,
                style: const TextStyle(
                  fontWeight: FontWeight.bold,
                  color: Colors.blueGrey,
                  fontSize: 13,
                ),
              ),
              const SizedBox(width: 8),
              Text(
                timeRange,
                style: TextStyle(color: Colors.grey[400], fontSize: 12),
              ),
              const Expanded(child: Divider(indent: 10, endIndent: 0)),
            ],
          ),
        ),
        ...items.map((item) => _buildMedicationCard(item)),
      ],
    );
  }

  Widget _buildMedicationCard(Map<String, dynamic> item) {
    final status = item['status']?.toString().toLowerCase();
    final bool isTaken = status == "taken";
    final bool hasSchedule = item['schedule_id'] != null;
    final bool alarmOn = item['alarm_enabled'] as bool? ?? true;

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.02),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            GestureDetector(
              onTap: () => _toggleMedication(item),
              child: Container(
                width: 28,
                height: 28,
                decoration: BoxDecoration(
                  color: isTaken ? AppTheme.primaryBlue : Colors.white,
                  border: Border.all(
                    color: isTaken ? AppTheme.primaryBlue : Colors.grey[300]!,
                    width: 2,
                  ),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: isTaken
                    ? const Icon(Icons.check, size: 20, color: Colors.white)
                    : hasSchedule
                        ? null
                        : Icon(LucideIcons.clock,
                            size: 16, color: Colors.grey[400]),
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    item['item_name'],
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      decoration: isTaken ? TextDecoration.lineThrough : null,
                      color: isTaken ? Colors.grey : Colors.black,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      Text(
                        item['intake_time'],
                        style: TextStyle(color: Colors.grey[500], fontSize: 13),
                      ),
                      const SizedBox(width: 8),
                      Text("•", style: TextStyle(color: Colors.grey[300])),
                      const SizedBox(width: 8),
                      Text(
                        item['dosage'],
                        style: TextStyle(color: Colors.grey[500], fontSize: 13),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            if (hasSchedule)
              IconButton(
                onPressed: () => _toggleAlarm(item),
                tooltip: alarmOn ? "알람 끄기" : "알람 켜기",
                visualDensity: VisualDensity.compact,
                icon: Icon(
                  alarmOn ? LucideIcons.bell : LucideIcons.bellOff,
                  size: 20,
                  color: alarmOn ? AppTheme.primaryBlue : Colors.grey[400],
                ),
              ),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: item['meal_timing'] == "식전"
                    ? Colors.orange.withOpacity(0.1)
                    : AppTheme.secondaryBlue,
                borderRadius: BorderRadius.circular(8),
              ),
              child: Text(
                item['meal_timing'],
                style: TextStyle(
                  color: item['meal_timing'] == "식전"
                      ? Colors.orange
                      : AppTheme.primaryBlue,
                  fontSize: 11,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
