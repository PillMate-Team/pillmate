import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:table_calendar/table_calendar.dart';
import 'package:pillmate_flutter/core/network/api_client.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';

class CalendarPage extends StatefulWidget {
  final int userId;

  const CalendarPage({super.key, required this.userId});

  @override
  State<CalendarPage> createState() => _CalendarPageState();
}

class _CalendarPageState extends State<CalendarPage> {
  final ApiClient _apiClient = ApiClient();

  DateTime _selectedDate = DateTime.now();
  DateTime _focusedDate = DateTime.now();

  List<dynamic> _medications = [];
  bool _isLoading = false;

  static const _weekdays = ['일', '월', '화', '수', '목', '금', '토'];

  @override
  void initState() {
    super.initState();
    _fetchMedications(_selectedDate);
  }

  Future<void> _fetchMedications(DateTime date) async {
    setState(() => _isLoading = true);
    try {
      final response = await _apiClient.get(
        '/users/${widget.userId}/today-medications',
        queryParameters: {'target_date': DateFormat('yyyy-MM-dd').format(date)},
      );
      setState(() {
        _medications =
            response.data is List ? response.data as List<dynamic> : [];
        _isLoading = false;
      });
    } catch (_) {
      setState(() {
        _medications = [];
        _isLoading = false;
      });
    }
  }

  /// "08:00:00" → "08:00"
  String _formatTime(String raw) {
    final parts = raw.split('.').first.split(':');
    return parts.length >= 2 ? '${parts[0]}:${parts[1]}' : raw;
  }

  /// 시간 기준 그룹화 → { "08:00:00": [...], "13:00:00": [...] }
  Map<String, List<Map<String, dynamic>>> _grouped() {
    final Map<String, List<Map<String, dynamic>>> result = {};
    for (final item in _medications) {
      final schedule = item['schedule'] as Map<String, dynamic>?;
      final time =
          (schedule?['scheduled_time']?.toString() ?? '').split('.').first;
      result.putIfAbsent(time, () => []).add(item as Map<String, dynamic>);
    }
    return result;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.backgroundSlate,
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        iconTheme: const IconThemeData(color: Colors.black),
      ),
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // ── 캘린더 ──────────────────────────────────────────────────────
          Container(
            margin: const EdgeInsets.symmetric(horizontal: 20),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(20),
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withValues(alpha: 0.05),
                  blurRadius: 10,
                  offset: const Offset(0, 4),
                ),
              ],
            ),
            child: TableCalendar(
              firstDay: DateTime.utc(2025, 1, 1),
              lastDay: DateTime.utc(2030, 12, 31),
              focusedDay: _focusedDate,
              calendarFormat: CalendarFormat.month,
              selectedDayPredicate: (day) => isSameDay(_selectedDate, day),
              onDaySelected: (selectedDay, focusedDay) {
                setState(() {
                  _selectedDate = selectedDay;
                  _focusedDate = focusedDay;
                });
                _fetchMedications(selectedDay);
              },
              headerStyle: const HeaderStyle(
                formatButtonVisible: false,
                titleCentered: true,
                titleTextStyle:
                    TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
              ),
              calendarStyle: const CalendarStyle(
                todayDecoration: BoxDecoration(
                    color: Colors.transparent, shape: BoxShape.circle),
                todayTextStyle: TextStyle(
                    color: AppTheme.primaryBlue, fontWeight: FontWeight.bold),
                selectedDecoration: BoxDecoration(
                    color: AppTheme.primaryBlue, shape: BoxShape.circle),
              ),
            ),
          ),
          const SizedBox(height: 20),
          // ── 날짜 헤더 ──────────────────────────────────────────────────
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20),
            child: Text(
              '${_selectedDate.month}월 ${_selectedDate.day}일 (${_weekdays[_selectedDate.weekday % 7]})',
              style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
            ),
          ),
          const SizedBox(height: 10),
          // ── 약 목록 ───────────────────────────────────────────────────
          Expanded(child: _buildBody()),
        ],
      ),
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(
          child: CircularProgressIndicator(color: AppTheme.primaryBlue));
    }

    if (_medications.isEmpty) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(LucideIcons.calendarX2, size: 52, color: Colors.grey[300]),
            const SizedBox(height: 14),
            const Text('이 날은 복약 일정이 없습니다.',
                style: TextStyle(color: Colors.grey, fontSize: 14)),
          ],
        ),
      );
    }

    final grouped = _grouped();
    final sortedTimes = grouped.keys.toList()..sort();

    return ListView(
      padding: const EdgeInsets.symmetric(horizontal: 20),
      children: [
        for (int i = 0; i < sortedTimes.length; i++) ...[
          _buildGroupHeader(i + 1, sortedTimes[i], grouped[sortedTimes[i]]!),
          ...grouped[sortedTimes[i]]!.map(_buildMedicationCard),
          const SizedBox(height: 4),
        ],
        const SizedBox(height: 80),
      ],
    );
  }

  // ── 회차 헤더 ────────────────────────────────────────────────────────────

  Widget _buildGroupHeader(
      int dose, String rawTime, List<Map<String, dynamic>> items) {
    final displayTime = _formatTime(rawTime);
    final allTaken = items.every((e) => e['status'] == 'taken');
    final anyMissed = items.any((e) => e['status'] == 'missed');

    final badgeColor = allTaken
        ? Colors.green
        : anyMissed
            ? Colors.redAccent
            : AppTheme.primaryBlue;

    return Padding(
      padding: const EdgeInsets.only(top: 14, bottom: 10),
      child: Row(
        children: [
          Container(
            padding:
                const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
            decoration: BoxDecoration(
              color: badgeColor,
              borderRadius: BorderRadius.circular(20),
            ),
            child: Text(
              '$dose회차',
              style: const TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.bold,
                  fontSize: 12),
            ),
          ),
          const SizedBox(width: 10),
          Text(
            displayTime,
            style: const TextStyle(
                fontWeight: FontWeight.bold,
                color: Colors.blueGrey,
                fontSize: 14),
          ),
          const SizedBox(width: 10),
          const Expanded(child: Divider(thickness: 1)),
        ],
      ),
    );
  }

  // ── 약 카드 (시간은 헤더에 표시되므로 생략) ───────────────────────────────

  Widget _buildMedicationCard(Map<String, dynamic> raw) {
    final schedule = raw['schedule'] as Map<String, dynamic>?;
    final status = raw['status']?.toString() ?? 'scheduled';
    final userMedication =
        schedule?['user_medication'] as Map<String, dynamic>?;
    final medication =
        userMedication?['medication'] as Map<String, dynamic>?;

    final drugName = medication?['drug_name']?.toString() ?? '이름 없음';
    final dosage = userMedication?['dosage']?.toString() ?? '1정';
    final mealTiming = schedule?['meal_timing']?.toString() ?? '식후';

    final isTaken = status == 'taken';
    final isMissed = status == 'missed';

    final statusColor = isTaken
        ? Colors.green
        : isMissed
            ? Colors.redAccent
            : AppTheme.primaryBlue;
    final statusBg = isTaken
        ? Colors.green.withValues(alpha: 0.08)
        : isMissed
            ? Colors.red.withValues(alpha: 0.08)
            : AppTheme.secondaryBlue;
    final statusLabel = isTaken ? '복용 완료' : isMissed ? '미복용' : mealTiming;

    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.03),
            blurRadius: 6,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Row(
        children: [
          Container(
            width: 38,
            height: 38,
            decoration: BoxDecoration(
              color: statusBg,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(
              isTaken
                  ? Icons.check_circle_outline
                  : isMissed
                      ? Icons.cancel_outlined
                      : LucideIcons.pill,
              color: statusColor,
              size: 20,
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  drugName,
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 15,
                    decoration: isTaken ? TextDecoration.lineThrough : null,
                    color: isTaken ? Colors.grey : Colors.black,
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  dosage,
                  style:
                      const TextStyle(fontSize: 12, color: Colors.grey),
                ),
              ],
            ),
          ),
          Container(
            padding:
                const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: statusBg,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(
              statusLabel,
              style: TextStyle(
                  color: statusColor,
                  fontSize: 11,
                  fontWeight: FontWeight.bold),
            ),
          ),
        ],
      ),
    );
  }
}
