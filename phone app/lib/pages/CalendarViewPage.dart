import 'package:flutter/material.dart';
import 'package:gmao_app/models/work_order.dart';
import 'package:gmao_app/pages/InterventionDetails.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/theme.dart';
import 'package:intl/intl.dart';
import 'package:table_calendar/table_calendar.dart';

/// A read-only month calendar of work orders, mirroring what
/// frontend/src/components/Calendar.tsx shows (minus its drag-and-drop
/// annual-planning editor and Excel import, which are desk/admin tools that
/// don't translate to a touch calendar).
class CalendarViewPage extends StatefulWidget {
  const CalendarViewPage({Key? key}) : super(key: key);

  @override
  State<CalendarViewPage> createState() => _CalendarViewPageState();
}

class _CalendarViewPageState extends State<CalendarViewPage> {
  late Future<List<WorkOrder>> _future;
  DateTime _focusedDay = DateTime.now();
  DateTime _selectedDay = DateTime.now();
  Map<DateTime, List<WorkOrder>> _byDay = {};

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  DateTime _dayKey(DateTime d) => DateTime(d.year, d.month, d.day);

  Future<List<WorkOrder>> _load() async {
    final orders = await Network().getWorkOrders();
    final map = <DateTime, List<WorkOrder>>{};
    for (final o in orders) {
      final key = _dayKey(o.scheduledDate);
      map.putIfAbsent(key, () => []).add(o);
    }
    setState(() => _byDay = map);
    return orders;
  }

  List<WorkOrder> _eventsFor(DateTime day) => _byDay[_dayKey(day)] ?? [];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Calendrier')),
      body: FutureBuilder<List<WorkOrder>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return Center(child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)));
          }
          final selectedEvents = _eventsFor(_selectedDay);
          return Column(
            children: [
              Card(
                margin: const EdgeInsets.all(12),
                child: TableCalendar<WorkOrder>(
                  firstDay: DateTime.utc(2020, 1, 1),
                  lastDay: DateTime.utc(2035, 12, 31),
                  focusedDay: _focusedDay,
                  selectedDayPredicate: (day) => isSameDay(_selectedDay, day),
                  eventLoader: _eventsFor,
                  calendarFormat: CalendarFormat.month,
                  availableCalendarFormats: const {CalendarFormat.month: 'Mois'},
                  onDaySelected: (selected, focused) {
                    setState(() {
                      _selectedDay = selected;
                      _focusedDay = focused;
                    });
                  },
                  onPageChanged: (focused) => _focusedDay = focused,
                  calendarStyle: CalendarStyle(
                    selectedDecoration: const BoxDecoration(color: AppColors.primary, shape: BoxShape.circle),
                    todayDecoration: BoxDecoration(color: AppColors.primary.withOpacity(0.3), shape: BoxShape.circle),
                    markerDecoration: const BoxDecoration(color: AppColors.secondary, shape: BoxShape.circle),
                  ),
                  headerStyle: const HeaderStyle(formatButtonVisible: false, titleCentered: true),
                ),
              ),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: Text(
                    DateFormat('EEEE dd MMMM yyyy', 'fr_FR').format(_selectedDay),
                    style: const TextStyle(fontWeight: FontWeight.bold),
                  ),
                ),
              ),
              const SizedBox(height: 8),
              Expanded(
                child: selectedEvents.isEmpty
                    ? Center(child: Text('Aucune intervention ce jour-là.', style: TextStyle(color: Colors.grey.shade600)))
                    : ListView.builder(
                        padding: const EdgeInsets.only(bottom: 12),
                        itemCount: selectedEvents.length,
                        itemBuilder: (context, index) {
                          final o = selectedEvents[index];
                          final color = statusColor(o.status);
                          return Card(
                            child: ListTile(
                              leading: CircleAvatar(backgroundColor: color.withOpacity(0.15), child: Icon(Icons.build, color: color)),
                              title: Text(o.title),
                              subtitle: Text('${o.equipment.name} · ${DateFormat.jm().format(o.scheduledDate)}'),
                              trailing: Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(color: color.withOpacity(0.15), borderRadius: BorderRadius.circular(20)),
                                child: Text(o.status, style: TextStyle(color: color, fontSize: 11, fontWeight: FontWeight.w600)),
                              ),
                              onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => InterventionDetails(workOrderId: o.id))),
                            ),
                          );
                        },
                      ),
              ),
            ],
          );
        },
      ),
    );
  }
}
