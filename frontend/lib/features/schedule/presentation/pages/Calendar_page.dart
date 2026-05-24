import 'package:flutter/material.dart';
import 'package:table_calendar/table_calendar.dart';
import 'package:pillmate_flutter/core/theme/app_theme.dart';

class CalendarPage extends StatefulWidget {
  const CalendarPage({super.key});

  @override
  State<CalendarPage> createState() => _CalendarPageState();
}

class _CalendarPageState extends State<CalendarPage> {
  DateTime _selectedDate = DateTime.now();
  DateTime _focusedDate = DateTime.now();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.backgroundSlate,
      appBar: AppBar(
          backgroundColor: Colors.transparent,
          elevation: 0,
          iconTheme: const IconThemeData(color: Colors.black)),
      body: Column(
        children: [
          Container(
            margin: const EdgeInsets.symmetric(horizontal: 20),
            decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(20),
                boxShadow: [
                  BoxShadow(
                      color: Colors.black.withOpacity(0.05),
                      blurRadius: 10,
                      offset: const Offset(0, 4))
                ]),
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
              },
              headerStyle: const HeaderStyle(
                  formatButtonVisible: false,
                  titleCentered: true,
                  titleTextStyle:
                      TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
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
          const Spacer(),
          Container(
            margin: const EdgeInsets.all(20),
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: Colors.grey.shade200)),
            child: const Row(
              children: [
                Icon(Icons.info_outline, color: AppTheme.primaryBlue),
                SizedBox(width: 10),
                Expanded(
                    child: Text(
                        "Tap on any date to see your medication schedule and track your daily adherence.",
                        style: TextStyle(fontSize: 12, color: Colors.grey))),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
