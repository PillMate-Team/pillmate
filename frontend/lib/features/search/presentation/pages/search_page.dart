import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/network/api_client.dart';
import 'package:pillmate_flutter/core/notifications/notification_service.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'package:pillmate_flutter/features/search/presentation/pages/medication_details_page.dart';

class SearchPage extends StatefulWidget {
  final int userId;

  const SearchPage({super.key, required this.userId});

  @override
  State<SearchPage> createState() => _SearchPageState();
}

class _SearchPageState extends State<SearchPage> {
  final TextEditingController _searchController = TextEditingController();
  final ApiClient _apiClient = ApiClient();
  List<dynamic> _searchResults = [];
  bool _isLoading = false;

  // 🔍 약 검색 API 호출
  Future<void> _performSearch() async {
    final query = _searchController.text.trim();
    if (query.isEmpty) return;

    setState(() => _isLoading = true);

    try {
      final response = await _apiClient.get(
        '/medications/search/drug',
        queryParameters: {'item_name': query},
      );
      setState(() {
        _searchResults = response.data;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _searchResults = [];
        _isLoading = false;
      });
      if (mounted) {
        String message = "검색 중 오류가 발생했습니다.";
        if (e is DioException && e.response?.data is Map) {
          final detail = (e.response!.data as Map)['detail'];
          if (detail != null) message = detail.toString();
        }
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(message)),
        );
      }
    }
  }

  String _timeOfDayFor(TimeOfDay time) {
    final h = time.hour;
    if (h >= 5 && h < 11) return 'morning';
    if (h >= 11 && h < 16) return 'afternoon';
    if (h >= 16 && h < 21) return 'evening';
    return 'night';
  }

  String _formatDate(DateTime d) =>
      '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  // 시간 + 종료일을 Map으로 반환
  Future<Map<String, dynamic>?> _showScheduleTimePicker(
      String drugName) async {
    List<TimeOfDay> times = [const TimeOfDay(hour: 8, minute: 0)];
    String durationMode = 'none'; // none | date | days
    DateTime? endDate;
    int? durationDays;

    final presets = [
      ('아침 식전', const TimeOfDay(hour: 7, minute: 30)),
      ('아침 식후', const TimeOfDay(hour: 8, minute: 0)),
      ('점심 식후', const TimeOfDay(hour: 13, minute: 0)),
      ('저녁 식후', const TimeOfDay(hour: 18, minute: 0)),
      ('취침 전', const TimeOfDay(hour: 22, minute: 0)),
    ];

    return showModalBottomSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModal) {
          // 기간 모드 칩 빌더
          Widget durationChip(String mode, String label) {
            final isSelected = durationMode == mode;
            return GestureDetector(
              onTap: () => setModal(() {
                durationMode = mode;
                if (mode == 'none') {
                  endDate = null;
                  durationDays = null;
                }
              }),
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 150),
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                decoration: BoxDecoration(
                  color: isSelected ? AppTheme.primaryBlue : Colors.white,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                      color: isSelected
                          ? AppTheme.primaryBlue
                          : Colors.grey.shade200),
                ),
                child: Text(label,
                    style: TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 12,
                        color: isSelected ? Colors.white : Colors.black87)),
              ),
            );
          }

          return Padding(
            padding: EdgeInsets.only(
              left: 24,
              right: 24,
              top: 24,
              bottom: MediaQuery.of(ctx).viewInsets.bottom + 24,
            ),
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(drugName,
                      style: const TextStyle(
                          fontWeight: FontWeight.bold, fontSize: 16)),
                  const SizedBox(height: 4),
                  const Text('복약 알림 시간을 설정해주세요',
                      style: TextStyle(color: Colors.grey, fontSize: 13)),
                  const SizedBox(height: 16),

                  // ── 프리셋 버튼 ────────────────────────────────────
                  SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: Row(
                      children: presets.map((p) {
                        final label = p.$1;
                        final pt = p.$2;
                        final isSelected = times.any(
                            (t) => t.hour == pt.hour && t.minute == pt.minute);
                        return Padding(
                          padding: const EdgeInsets.only(right: 8),
                          child: GestureDetector(
                            onTap: () {
                              if (isSelected) {
                                setModal(() => times.removeWhere((t) =>
                                    t.hour == pt.hour &&
                                    t.minute == pt.minute));
                              } else if (times.length < 4) {
                                setModal(() {
                                  times.add(pt);
                                  times.sort((a, b) =>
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
                                color: isSelected
                                    ? AppTheme.primaryBlue
                                    : Colors.grey[100],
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

                  const SizedBox(height: 16),

                  // ── 선택된 시간 목록 ───────────────────────────────
                  ...times.asMap().entries.map((entry) {
                    final i = entry.key;
                    final t = entry.value;
                    return Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 16, vertical: 12),
                        decoration: BoxDecoration(
                          color: AppTheme.secondaryBlue,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                              color: AppTheme.primaryBlue
                                  .withValues(alpha: 0.2)),
                        ),
                        child: Row(
                          children: [
                            const Icon(LucideIcons.clock,
                                color: AppTheme.primaryBlue, size: 18),
                            const SizedBox(width: 10),
                            Text(t.format(ctx),
                                style: const TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.bold,
                                    color: AppTheme.primaryBlue)),
                            const Spacer(),
                            GestureDetector(
                              onTap: () async {
                                final picked = await showTimePicker(
                                    context: ctx, initialTime: t);
                                if (picked != null) {
                                  setModal(() => times[i] = picked);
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
                                        color: AppTheme.primaryBlue,
                                        size: 14),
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
                            if (times.length > 1) ...[
                              const SizedBox(width: 8),
                              GestureDetector(
                                onTap: () =>
                                    setModal(() => times.removeAt(i)),
                                child: const Icon(
                                    Icons.remove_circle_outline,
                                    color: Colors.redAccent,
                                    size: 20),
                              ),
                            ],
                          ],
                        ),
                      ),
                    );
                  }),

                  if (times.length < 4)
                    Padding(
                      padding: const EdgeInsets.only(top: 4, bottom: 8),
                      child: TextButton.icon(
                        onPressed: () async {
                          final defaultHour =
                              (times.last.hour + 4).clamp(0, 23);
                          final picked = await showTimePicker(
                            context: ctx,
                            initialTime:
                                TimeOfDay(hour: defaultHour, minute: 0),
                          );
                          if (picked != null) {
                            setModal(() => times.add(picked));
                          }
                        },
                        icon: const Icon(Icons.add, size: 18),
                        label: const Text('직접 입력'),
                        style: TextButton.styleFrom(
                            foregroundColor: AppTheme.primaryBlue),
                      ),
                    ),

                  const Divider(height: 24),

                  // ── 복용 기간 ──────────────────────────────────────
                  const Text('복용 기간',
                      style: TextStyle(
                          fontWeight: FontWeight.bold,
                          fontSize: 13,
                          color: Colors.grey)),
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      durationChip('none', '무기한'),
                      const SizedBox(width: 8),
                      durationChip('date', '기한 설정'),
                      const SizedBox(width: 8),
                      durationChip('days', '복용 일수'),
                    ],
                  ),

                  // 기한 직접 설정
                  if (durationMode == 'date') ...[
                    const SizedBox(height: 12),
                    GestureDetector(
                      onTap: () async {
                        final now = DateTime.now();
                        final picked = await showDatePicker(
                          context: ctx,
                          initialDate:
                              endDate ?? now.add(const Duration(days: 7)),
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
                        if (picked != null) setModal(() => endDate = picked);
                      },
                      child: Container(
                        width: double.infinity,
                        padding: const EdgeInsets.symmetric(
                            horizontal: 16, vertical: 14),
                        decoration: BoxDecoration(
                          color: AppTheme.secondaryBlue,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                              color: AppTheme.primaryBlue
                                  .withValues(alpha: 0.3)),
                        ),
                        child: Row(
                          children: [
                            const Icon(Icons.calendar_today_outlined,
                                color: AppTheme.primaryBlue, size: 18),
                            const SizedBox(width: 12),
                            Text(
                              endDate != null
                                  ? '종료일: ${_formatDate(endDate!)}'
                                  : '종료일을 선택해주세요',
                              style: TextStyle(
                                fontSize: 14,
                                color: endDate != null
                                    ? AppTheme.primaryBlue
                                    : Colors.grey,
                                fontWeight: endDate != null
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
                  if (durationMode == 'days') ...[
                    const SizedBox(height: 12),
                    SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: Row(
                        children: [7, 14, 30, 60, 90].map((days) {
                          final isSelected = durationDays == days;
                          return Padding(
                            padding: const EdgeInsets.only(right: 8),
                            child: GestureDetector(
                              onTap: () => setModal(() {
                                durationDays = days;
                                endDate = DateTime.now()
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
                                child: Text('$days일',
                                    style: TextStyle(
                                        fontWeight: FontWeight.bold,
                                        fontSize: 13,
                                        color: isSelected
                                            ? Colors.white
                                            : Colors.black87)),
                              ),
                            ),
                          );
                        }).toList(),
                      ),
                    ),
                    if (endDate != null) ...[
                      const SizedBox(height: 10),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.symmetric(
                            horizontal: 16, vertical: 12),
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
                              '오늘부터 ${durationDays}일 → 종료일: ${_formatDate(endDate!)}',
                              style: const TextStyle(
                                  fontSize: 12,
                                  color: AppTheme.primaryBlue,
                                  fontWeight: FontWeight.w500),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ],

                  const SizedBox(height: 16),
                  SizedBox(
                    width: double.infinity,
                    child: ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.primaryBlue,
                        shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(12)),
                        padding: const EdgeInsets.symmetric(vertical: 14),
                      ),
                      onPressed: () => Navigator.pop(ctx, {
                        'times': times,
                        'endDate': endDate,
                      }),
                      child: const Text('알림 설정 완료',
                          style: TextStyle(
                              color: Colors.white,
                              fontWeight: FontWeight.bold,
                              fontSize: 16)),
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

  // ➕ [+] 버튼 클릭: 시간 선택 → 약 등록 → 스케줄 생성(복수) → 알림 예약
  Future<void> _addToCabinet(Map<String, dynamic> item) async {
    final drugName = item['itemName']?.toString() ?? '선택한 약';

    final result = await _showScheduleTimePicker(drugName);
    if (result == null || !mounted) return;

    final pickedTimes = result['times'] as List<TimeOfDay>;
    final endDate = result['endDate'] as DateTime?;
    if (pickedTimes.isEmpty) return;

    try {
      // 1. 약 등록
      final medResponse = await _apiClient.post(
        '/users/${widget.userId}/medications/from-external',
        data: {
          "item_seq": item['itemSeq']?.toString() ?? "",
          "dosage": "1정",
          "frequency": "매일",
          "drug_name": drugName,
          "manufacturer": item['entpName']?.toString() ?? "제조사 정보 없음",
          "efficacy": item['efcyQesitm']?.toString() ?? "효능 정보 없음",
          "warning": item['atpnQesitm']?.toString() ?? "주의사항 정보 없음",
          if (endDate != null) "end_date": _formatDate(endDate),
        },
      );

      final medData = medResponse.data as Map<String, dynamic>;
      final medId = medData['user_medication_id'] ?? medData['id'];
      if (medId == null) throw Exception('약 등록 응답에 id가 없습니다.');

      // 2. 각 시간마다 스케줄 생성 + 알림 예약
      for (final time in pickedTimes) {
        final formattedTime =
            '${time.hour.toString().padLeft(2, '0')}:${time.minute.toString().padLeft(2, '0')}:00';

        final scheduleResponse = await _apiClient.post(
          '/users/${widget.userId}/medication-schedules',
          data: {
            "user_medication_id": medId,
            "time_of_day": _timeOfDayFor(time),
            "scheduled_time": formattedTime,
            "meal_timing": "식후",
            "enabled": true,
          },
        );

        final scheduleData = scheduleResponse.data as Map<String, dynamic>;
        final scheduleId = scheduleData['id'] as int?;
        if (scheduleId != null) {
          NotificationService.scheduleMedicationReminder(
            scheduleId: scheduleId,
            drugName: drugName,
            scheduledTime: formattedTime,
            mealTiming: '식후',
          ).catchError((_) {});
        }
      }

      if (mounted) {
        final timeLabels =
            pickedTimes.map((t) => t.format(context)).join(', ');
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('$drugName 등록 완료. 알림: $timeLabels'),
            backgroundColor: AppTheme.primaryBlue,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('약 추가에 실패했습니다: $e'),
            backgroundColor: Colors.redAccent,
          ),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.backgroundSlate,
      appBar: AppBar(
        title: const Text(
          "약 검색",
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        backgroundColor: Colors.white,
        surfaceTintColor: Colors.transparent,
      ),
      body: Column(
        children: [
          _buildSearchBar(),
          Expanded(
            child: _isLoading
                ? const Center(
                    child: CircularProgressIndicator(
                      color: AppTheme.primaryBlue,
                    ),
                  )
                : _searchResults.isEmpty
                    ? _buildEmptyState()
                    : _buildResultList(),
          ),
        ],
      ),
    );
  }

  Widget _buildSearchBar() {
    return Container(
      padding: const EdgeInsets.all(16),
      color: Colors.white,
      child: TextField(
        controller: _searchController,
        onSubmitted: (_) => _performSearch(),
        decoration: InputDecoration(
          hintText: "약 이름을 입력하세요 (예: 타이레놀)",
          prefixIcon: const Icon(
            LucideIcons.search,
            color: AppTheme.primaryBlue,
          ),
          suffixIcon: IconButton(
            icon: const Icon(
              LucideIcons.arrowRight,
              color: AppTheme.primaryBlue,
            ),
            onPressed: _performSearch,
          ),
          filled: true,
          fillColor: AppTheme.backgroundSlate,
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(15),
            borderSide: BorderSide.none,
          ),
          contentPadding: const EdgeInsets.symmetric(vertical: 12),
        ),
      ),
    );
  }

  Widget _buildEmptyState() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(LucideIcons.pill, size: 64, color: Colors.grey[300]),
          const SizedBox(height: 16),
          const Text("검색 결과가 없습니다.", style: TextStyle(color: Colors.grey)),
        ],
      ),
    );
  }

  Widget _buildResultList() {
    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: _searchResults.length,
      itemBuilder: (context, index) {
        final item = _searchResults[index];
        return _buildDrugCard(item);
      },
    );
  }

  Widget _buildDrugCard(Map<String, dynamic> item) {
    final imageUrl = item['itemImage'];

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.03),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: InkWell(
        onTap: () {
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (context) => MedicationDetailsPage(medication: item),
            ),
          );
        },
        borderRadius: BorderRadius.circular(20),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: imageUrl != null && imageUrl != ""
                    ? Image.network(
                        imageUrl,
                        width: 70,
                        height: 70,
                        fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) => _buildPlaceholderImage(),
                      )
                    : _buildPlaceholderImage(),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      item['itemName'] ?? "이름 없음",
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 16,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      item['entpName'] ?? "제조사 정보 없음",
                      style: TextStyle(color: Colors.grey[600], fontSize: 13),
                    ),
                    const SizedBox(height: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 8,
                        vertical: 2,
                      ),
                      decoration: BoxDecoration(
                        color: AppTheme.secondaryBlue,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        item['spcltyPblc'] ?? "일반의약품",
                        style: const TextStyle(
                          color: AppTheme.primaryBlue,
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              IconButton(
                onPressed: () => _addToCabinet(item),
                icon: const Icon(
                  LucideIcons.plusCircle,
                  color: AppTheme.primaryBlue,
                  size: 28,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildPlaceholderImage() {
    return Container(
      width: 70,
      height: 70,
      color: AppTheme.secondaryBlue,
      child: const Icon(LucideIcons.pill, color: AppTheme.primaryBlue),
    );
  }
}
