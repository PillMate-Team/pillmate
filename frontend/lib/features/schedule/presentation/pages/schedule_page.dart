import 'package:flutter/material.dart';
import 'package:lucide_icons/lucide_icons.dart';
import 'package:pillmate_flutter/core/network/api_client.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';
import 'package:intl/intl.dart';

class SchedulePage extends StatefulWidget {
  const SchedulePage({super.key});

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
      final response = await _apiClient.get('/api/user/medications');
      setState(() {
        _schedules = response.data;
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(const SnackBar(content: Text("일정을 불러오는 데 실패했습니다.")));
      }
    }
  }

  Future<void> _toggleMedication(String itemCode, String slot) async {
    // Optimistic UI Update
    setState(() {
      final index = _schedules.indexWhere(
        (s) => s['item_code'] == itemCode && s['slot'] == slot,
      );
      if (index != -1) {
        _schedules[index]['status'] =
            _schedules[index]['status'] == "Taken" ? "Pending" : "Taken";
      }
    });

    try {
      await _apiClient.patch(
        '/api/user/medications/toggle',
        data: {'item_code': itemCode, 'slot': slot},
      );
    } catch (e) {
      // Revert on error
      _fetchSchedules();
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(const SnackBar(content: Text("상태 업데이트에 실패했습니다.")));
      }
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
                        color: AppTheme.primaryBlue,
                      ),
                    )
                  : _buildScheduleTimeline(),
            ),
          ],
        ),
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () {
          // Navigator.push(context, MaterialPageRoute(builder: (context) => const AddMedicationPage()));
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
              Text(
                DateFormat('MMMM yyyy').format(_selectedDate).toUpperCase(),
                style: const TextStyle(
                  color: Colors.grey,
                  fontWeight: FontWeight.bold,
                  fontSize: 12,
                ),
              ),
              const Text(
                "복약 알림",
                style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
              ),
            ],
          ),
          TextButton.icon(
            onPressed: () {},
            icon: const Icon(
              LucideIcons.calendar,
              size: 18,
              color: AppTheme.primaryBlue,
            ),
            label: const Text(
              "CALENDAR VIEW",
              style: TextStyle(
                color: AppTheme.primaryBlue,
                fontWeight: FontWeight.bold,
                fontSize: 12,
              ),
            ),
            style: TextButton.styleFrom(
              backgroundColor: AppTheme.secondaryBlue,
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(10),
              ),
            ),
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
          final isSelected = date.day == _selectedDate.day;

          return GestureDetector(
            onTap: () => setState(() => _selectedDate = date),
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
      "lunch": [],
      "dinner": [],
      "bedtime": [],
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
        if (grouped["lunch"]!.isNotEmpty)
          _buildTimeSection("🍴 LUNCH", "11:00 - 14:00", grouped["lunch"]!),
        if (grouped["dinner"]!.isNotEmpty)
          _buildTimeSection("🌙 DINNER", "18:00 - 21:00", grouped["dinner"]!),
        if (grouped["bedtime"]!.isNotEmpty)
          _buildTimeSection("🛌 BEDTIME", "22:00 - 01:00", grouped["bedtime"]!),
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
        ...items.map((item) => _buildMedicationCard(item)).toList(),
      ],
    );
  }

  Widget _buildMedicationCard(Map<String, dynamic> item) {
    final bool isTaken = item['status'] == "Taken";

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
              onTap: () => _toggleMedication(item['item_code'], item['slot']),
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
                    : null,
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
