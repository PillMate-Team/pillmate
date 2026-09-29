import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/notifications/notification_service.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'dart:convert';
import 'package:http/http.dart' as http;

class AddMedicationPage extends StatefulWidget {
  final int userId;

  const AddMedicationPage({super.key, required this.userId});

  @override
  State<AddMedicationPage> createState() => _AddMedicationPageState();
}

class _AddMedicationPageState extends State<AddMedicationPage> {
  final TextEditingController _nameController = TextEditingController();
  final TextEditingController _dosageController = TextEditingController();
  String _selectedUnit = '정';
  String _selectedFrequency = '매일';
  final List<TimeOfDay> _selectedTimes = [const TimeOfDay(hour: 8, minute: 0)];

  // 복용 기간
  String _durationMode = 'none'; // none | date | days
  DateTime? _endDate;
  int? _durationDays;

  // 검색 결과
  Map<String, dynamic>? _selectedDrug;

  String _formatDate(DateTime d) =>
      '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  String _timeOfDayFor(TimeOfDay time) {
    final hour = time.hour;
    if (hour >= 5 && hour < 11) return 'morning';
    if (hour >= 11 && hour < 16) return 'afternoon';
    if (hour >= 16 && hour < 21) return 'evening';
    return 'night';
  }

  Future<void> _searchDrug() async {
    final name = _nameController.text;
    if (name.isEmpty) return;

    try {
      final response = await http.get(Uri.parse(
          'http://192.168.55.70:8000/medications/search/drug?item_name=$name'));
      if (response.statusCode == 200) {
        final List<dynamic> results = json.decode(utf8.decode(response.bodyBytes));
        if (results.isNotEmpty) {
          final firstResult = results.first as Map<String, dynamic>;
          final normalizedDrug = {
            'item_seq': firstResult['itemSeq']?.toString() ??
                firstResult['item_seq']?.toString(),
            'drug_name': firstResult['itemName']?.toString() ??
                firstResult['item_name']?.toString(),
            'manufacturer': firstResult['entpName']?.toString() ??
                firstResult['manufacturer']?.toString(),
            'efficacy': firstResult['efcyQesitm']?.toString() ??
                firstResult['efficacy']?.toString(),
            'warning': firstResult['atpnQesitm']?.toString() ??
                firstResult['warning']?.toString(),
          };

          setState(() {
            _selectedDrug = normalizedDrug;
            _nameController.text =
                normalizedDrug['drug_name'] ?? _nameController.text;
          });
        } else {
          if (mounted) {
            ScaffoldMessenger.of(context)
                .showSnackBar(const SnackBar(content: Text('검색 결과가 없습니다.')));
          }
        }
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('검색 실패: $e')));
      }
    }
  }

  Future<void> _registerMedication() async {
    if (_selectedDrug == null) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('약을 먼저 검색하고 선택해주세요.')));
      return;
    }

    try {
      final body = {
        "item_seq": _selectedDrug!['item_seq']?.toString() ?? '',
        "dosage":
            _dosageController.text.trim().isEmpty
                ? '1$_selectedUnit'
                : '${_dosageController.text.trim()}$_selectedUnit',
        "frequency": _selectedFrequency,
        "drug_name": _selectedDrug!['drug_name']?.toString() ?? '',
        "manufacturer":
            _selectedDrug!['manufacturer']?.toString() ?? '제조사 정보 없음',
        "efficacy": _selectedDrug!['efficacy']?.toString() ?? '효능 정보 없음',
        "warning": _selectedDrug!['warning']?.toString() ?? '주의사항 정보 없음',
        if (_endDate != null) "end_date": _formatDate(_endDate!),
      };

      final medResponse = await http.post(
        Uri.parse(
            'http://192.168.55.70:8000/users/${widget.userId}/medications/from-external'),
        headers: {"Content-Type": "application/json"},
        body: json.encode(body),
      );

      if (medResponse.statusCode != 200 && medResponse.statusCode != 201) {
        throw Exception('약 등록 실패: ${utf8.decode(medResponse.bodyBytes)}');
      }

      final medData = json.decode(utf8.decode(medResponse.bodyBytes)) as Map<String, dynamic>;
      final medId = medData['user_medication_id'] ?? medData['id'];

      if (medId == null) {
        throw Exception('약 등록 응답에 user_medication_id가 없습니다: $medData');
      }

      for (final time in _selectedTimes) {
        final String formattedTime =
            "${time.hour.toString().padLeft(2, '0')}:${time.minute.toString().padLeft(2, '0')}:00";

        final scheduleResponse = await http.post(
          Uri.parse(
              'http://192.168.55.70:8000/users/${widget.userId}/medication-schedules'),
          headers: {"Content-Type": "application/json"},
          body: json.encode({
            "user_medication_id": medId,
            "time_of_day": _timeOfDayFor(time),
            "scheduled_time": formattedTime,
            "meal_timing": "식후",
            "enabled": true
          }),
        );

        if (scheduleResponse.statusCode != 200 &&
            scheduleResponse.statusCode != 201) {
          throw Exception('스케줄 등록 실패: ${utf8.decode(scheduleResponse.bodyBytes)}');
        }

        final scheduleData =
            json.decode(utf8.decode(scheduleResponse.bodyBytes)) as Map<String, dynamic>;
        final scheduleId = scheduleData['id'] as int?;
        if (scheduleId != null) {
          NotificationService.scheduleMedicationReminder(
            scheduleId: scheduleId,
            drugName: _selectedDrug!['drug_name']?.toString() ?? '약',
            scheduledTime: formattedTime,
            mealTiming: '식후',
          ).catchError((_) {});
        }
      }
      if (mounted) Navigator.pop(context, true);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('오류 발생: $e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        leading: IconButton(
          icon: const Icon(Icons.close, color: Colors.black),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text("약 등록하기",
            style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold)),
        centerTitle: true,
        backgroundColor: Colors.white,
        elevation: 0,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildBasicInfoSection(),
            const SizedBox(height: 24),
            _buildFrequencySection(),
            const SizedBox(height: 24),
            _buildTimeSection(),
            const SizedBox(height: 24),
            _buildDurationSection(),
            const SizedBox(height: 24),
          ],
        ),
      ),
      bottomNavigationBar: Padding(
        padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
        child: _buildSubmitButton(),
      ),
    );
  }

  // ── 기본 정보 ─────────────────────────────────────────────────────

  Widget _buildBasicInfoSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("기본 정보",
            style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey)),
        const SizedBox(height: 10),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _nameController,
                decoration: InputDecoration(
                  hintText: "약 이름을 입력하세요",
                  filled: true,
                  fillColor: Colors.grey[100],
                  border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(12),
                      borderSide: BorderSide.none),
                ),
              ),
            ),
            const SizedBox(width: 8),
            IconButton(
              icon: const Icon(Icons.search, color: AppTheme.primaryBlue),
              onPressed: _searchDrug,
            ),
          ],
        ),
        const SizedBox(height: 10),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _dosageController,
                keyboardType: TextInputType.number,
                decoration: InputDecoration(
                  hintText: "복용량",
                  filled: true,
                  fillColor: Colors.grey[100],
                  border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(12),
                      borderSide: BorderSide.none),
                ),
              ),
            ),
            const SizedBox(width: 10),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12),
              decoration: BoxDecoration(
                  color: Colors.grey[100],
                  borderRadius: BorderRadius.circular(12)),
              child: DropdownButton<String>(
                value: _selectedUnit,
                underline: const SizedBox(),
                items: ['정', '포', 'ml']
                    .map((e) => DropdownMenuItem(value: e, child: Text(e)))
                    .toList(),
                onChanged: (val) => setState(() => _selectedUnit = val!),
              ),
            ),
          ],
        ),
      ],
    );
  }

  // ── 복용 빈도 ─────────────────────────────────────────────────────

  Widget _buildFrequencySection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("복용 빈도",
            style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey)),
        const SizedBox(height: 10),
        Row(
          children: ['매일', '특정 요일', '간격'].map((f) {
            final isSelected = _selectedFrequency == f;
            return Expanded(
              child: GestureDetector(
                onTap: () => setState(() => _selectedFrequency = f),
                child: Container(
                  margin: const EdgeInsets.symmetric(horizontal: 4),
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  decoration: BoxDecoration(
                    color: isSelected ? AppTheme.primaryBlue : Colors.grey[100],
                    borderRadius: BorderRadius.circular(12),
                  ),
                  alignment: Alignment.center,
                  child: Text(f,
                      style: TextStyle(
                          color: isSelected ? Colors.white : Colors.black,
                          fontWeight: FontWeight.bold)),
                ),
              ),
            );
          }).toList(),
        ),
      ],
    );
  }

  // ── 알림 시간 ─────────────────────────────────────────────────────

  Widget _buildTimeSection() {
    final presets = [
      ('아침 식전', const TimeOfDay(hour: 7, minute: 30)),
      ('아침 식후', const TimeOfDay(hour: 8, minute: 0)),
      ('점심 식후', const TimeOfDay(hour: 13, minute: 0)),
      ('저녁 식후', const TimeOfDay(hour: 18, minute: 0)),
      ('취침 전', const TimeOfDay(hour: 22, minute: 0)),
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("알림 시간",
            style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey)),
        const SizedBox(height: 10),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: presets.map((p) {
              final label = p.$1;
              final pt = p.$2;
              final isSelected = _selectedTimes
                  .any((t) => t.hour == pt.hour && t.minute == pt.minute);
              return Padding(
                padding: const EdgeInsets.only(right: 8),
                child: GestureDetector(
                  onTap: () {
                    if (isSelected) {
                      setState(() => _selectedTimes.removeWhere(
                          (t) => t.hour == pt.hour && t.minute == pt.minute));
                    } else if (_selectedTimes.length < 4) {
                      setState(() {
                        _selectedTimes.add(pt);
                        _selectedTimes.sort((a, b) =>
                            (a.hour * 60 + a.minute)
                                .compareTo(b.hour * 60 + b.minute));
                      });
                    }
                  },
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 150),
                    padding: const EdgeInsets.symmetric(
                        horizontal: 14, vertical: 8),
                    decoration: BoxDecoration(
                      color: isSelected ? AppTheme.primaryBlue : Colors.white,
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(
                        color: isSelected
                            ? AppTheme.primaryBlue
                            : Colors.grey.shade200,
                      ),
                    ),
                    child: Column(
                      children: [
                        Text(label,
                            style: TextStyle(
                                fontSize: 10,
                                color: isSelected
                                    ? Colors.white70
                                    : Colors.grey)),
                        const SizedBox(height: 2),
                        Text(
                          '${pt.hour.toString().padLeft(2, '0')}:${pt.minute.toString().padLeft(2, '0')}',
                          style: TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.bold,
                              color: isSelected
                                  ? Colors.white
                                  : Colors.black87),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            }).toList(),
          ),
        ),
        const SizedBox(height: 12),
        ..._selectedTimes.asMap().entries.map((entry) {
          final i = entry.key;
          final time = entry.value;
          return Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Container(
              padding:
                  const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              decoration: BoxDecoration(
                color: AppTheme.secondaryBlue,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(
                    color: AppTheme.primaryBlue.withValues(alpha: 0.2)),
              ),
              child: Row(
                children: [
                  const Icon(LucideIcons.clock,
                      color: AppTheme.primaryBlue, size: 18),
                  const SizedBox(width: 10),
                  Text(time.format(context),
                      style: const TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                          color: AppTheme.primaryBlue)),
                  const Spacer(),
                  GestureDetector(
                    onTap: () async {
                      final picked = await showTimePicker(
                          context: context, initialTime: time);
                      if (picked != null) {
                        setState(() => _selectedTimes[i] = picked);
                      }
                    },
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 10, vertical: 5),
                      decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius: BorderRadius.circular(8)),
                      child: const Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.edit_outlined,
                              color: AppTheme.primaryBlue, size: 14),
                          SizedBox(width: 4),
                          Text('수정',
                              style: TextStyle(
                                  fontSize: 12,
                                  color: AppTheme.primaryBlue,
                                  fontWeight: FontWeight.bold)),
                        ],
                      ),
                    ),
                  ),
                  if (_selectedTimes.length > 1) ...[
                    const SizedBox(width: 8),
                    GestureDetector(
                      onTap: () =>
                          setState(() => _selectedTimes.removeAt(i)),
                      child: const Icon(Icons.remove_circle_outline,
                          color: Colors.redAccent, size: 20),
                    ),
                  ],
                ],
              ),
            ),
          );
        }),
        if (_selectedTimes.length < 4)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: OutlinedButton.icon(
              onPressed: () async {
                final defaultHour =
                    (_selectedTimes.last.hour + 4).clamp(0, 23);
                final picked = await showTimePicker(
                  context: context,
                  initialTime: TimeOfDay(hour: defaultHour, minute: 0),
                );
                if (picked != null) setState(() => _selectedTimes.add(picked));
              },
              icon: const Icon(Icons.add, size: 18),
              label: const Text('직접 입력'),
              style: OutlinedButton.styleFrom(
                foregroundColor: AppTheme.primaryBlue,
                side: const BorderSide(color: AppTheme.primaryBlue),
                shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(10)),
              ),
            ),
          ),
      ],
    );
  }

  // ── 복용 기간 ─────────────────────────────────────────────────────

  Widget _buildDurationSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text("복용 기간",
            style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey)),
        const SizedBox(height: 10),

        // 모드 선택 칩
        Row(
          children: [
            _durationModeChip('none', '무기한'),
            const SizedBox(width: 8),
            _durationModeChip('date', '기한 직접 설정'),
            const SizedBox(width: 8),
            _durationModeChip('days', '복용 일수'),
          ],
        ),

        // 기한 직접 설정
        if (_durationMode == 'date') ...[
          const SizedBox(height: 12),
          GestureDetector(
            onTap: () async {
              final now = DateTime.now();
              final picked = await showDatePicker(
                context: context,
                initialDate: _endDate ?? now.add(const Duration(days: 7)),
                firstDate: now,
                lastDate: now.add(const Duration(days: 365)),
                builder: (context, child) => Theme(
                  data: Theme.of(context).copyWith(
                    colorScheme: const ColorScheme.light(
                        primary: AppTheme.primaryBlue),
                  ),
                  child: child!,
                ),
              );
              if (picked != null) setState(() => _endDate = picked);
            },
            child: Container(
              width: double.infinity,
              padding:
                  const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
              decoration: BoxDecoration(
                color: AppTheme.secondaryBlue,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(
                    color: AppTheme.primaryBlue.withValues(alpha: 0.3)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.calendar_today_outlined,
                      color: AppTheme.primaryBlue, size: 18),
                  const SizedBox(width: 12),
                  Text(
                    _endDate != null
                        ? '종료일: ${_formatDate(_endDate!)}'
                        : '종료일을 선택해주세요',
                    style: TextStyle(
                      fontSize: 15,
                      color: _endDate != null
                          ? AppTheme.primaryBlue
                          : Colors.grey,
                      fontWeight: _endDate != null
                          ? FontWeight.bold
                          : FontWeight.normal,
                    ),
                  ),
                  const Spacer(),
                  const Icon(Icons.chevron_right,
                      color: AppTheme.primaryBlue),
                ],
              ),
            ),
          ),
        ],

        // 복용 일수
        if (_durationMode == 'days') ...[
          const SizedBox(height: 12),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [7, 14, 30, 60, 90].map((days) {
                final isSelected = _durationDays == days;
                return Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: GestureDetector(
                    onTap: () => setState(() {
                      _durationDays = days;
                      _endDate = DateTime.now()
                          .add(Duration(days: days - 1));
                    }),
                    child: AnimatedContainer(
                      duration: const Duration(milliseconds: 150),
                      padding: const EdgeInsets.symmetric(
                          horizontal: 18, vertical: 10),
                      decoration: BoxDecoration(
                        color: isSelected
                            ? AppTheme.primaryBlue
                            : Colors.white,
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(
                            color: isSelected
                                ? AppTheme.primaryBlue
                                : Colors.grey.shade200),
                      ),
                      child: Text(
                        '$days일',
                        style: TextStyle(
                            fontWeight: FontWeight.bold,
                            fontSize: 13,
                            color: isSelected
                                ? Colors.white
                                : Colors.black87),
                      ),
                    ),
                  ),
                );
              }).toList(),
            ),
          ),
          if (_endDate != null) ...[
            const SizedBox(height: 10),
            Container(
              width: double.infinity,
              padding:
                  const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              decoration: BoxDecoration(
                color: AppTheme.secondaryBlue,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Row(
                children: [
                  const Icon(Icons.info_outline,
                      color: AppTheme.primaryBlue, size: 16),
                  const SizedBox(width: 10),
                  Text(
                    '오늘부터 $_durationDays일 → 종료일: ${_formatDate(_endDate!)}',
                    style: const TextStyle(
                        fontSize: 13,
                        color: AppTheme.primaryBlue,
                        fontWeight: FontWeight.w500),
                  ),
                ],
              ),
            ),
          ],
        ],
      ],
    );
  }

  Widget _durationModeChip(String mode, String label) {
    final isSelected = _durationMode == mode;
    return GestureDetector(
      onTap: () => setState(() {
        _durationMode = mode;
        if (mode == 'none') {
          _endDate = null;
          _durationDays = null;
        }
      }),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 150),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
        decoration: BoxDecoration(
          color: isSelected ? AppTheme.primaryBlue : Colors.white,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(
              color:
                  isSelected ? AppTheme.primaryBlue : Colors.grey.shade200),
        ),
        child: Text(
          label,
          style: TextStyle(
              fontWeight: FontWeight.bold,
              fontSize: 13,
              color: isSelected ? Colors.white : Colors.black87),
        ),
      ),
    );
  }

  // ── 등록 버튼 ─────────────────────────────────────────────────────

  Widget _buildSubmitButton() {
    return SizedBox(
      width: double.infinity,
      height: 50,
      child: ElevatedButton(
        style: ElevatedButton.styleFrom(
            backgroundColor: AppTheme.primaryBlue,
            shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12))),
        onPressed: _registerMedication,
        child: const Text("등록 완료",
            style: TextStyle(
                color: Colors.white,
                fontWeight: FontWeight.bold,
                fontSize: 16)),
      ),
    );
  }
}
