import 'package:flutter/material.dart';
import 'package:gmao_app/models/work_order.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/widgets/interventionWidget.dart';

class ListOfInterventions extends StatefulWidget {
  DateTime date;
  ListOfInterventions({Key? key, required this.date}) : super(key: key);

  @override
  State<ListOfInterventions> createState() => _ListOfInterventionsState();
}

class _ListOfInterventionsState extends State<ListOfInterventions> {
  late Future<List<WorkOrder>> futureWorkOrders;

  @override
  void initState() {
    super.initState();
    futureWorkOrders = Network().getWorkOrders();
  }

  bool _sameDay(DateTime a, DateTime b) => a.year == b.year && a.month == b.month && a.day == b.day;

  Widget build(BuildContext context) {

    return FutureBuilder <List<WorkOrder>>(
      future: futureWorkOrders,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Padding(
            padding: EdgeInsets.all(40),
            child: Center(child: CircularProgressIndicator()),
          );
        }
        if (snapshot.hasError) {
          return Padding(
            padding: const EdgeInsets.all(20),
            child: Text("${snapshot.error}", style: TextStyle(color: Colors.red)),
          );
        }
        final data = (snapshot.data ?? []).where((wo) => _sameDay(wo.scheduledDate, widget.date)).toList();
        if (data.isEmpty) {
          return Center(
            child: Padding(
              padding: const EdgeInsets.all(30),
              child: Text(
                'Aucune intervention ce jour-là.',
                style: TextStyle(fontSize: 18, color: Colors.black54),
              ),
            ),
          );
        }
        return ListView.separated(
          shrinkWrap: true,
          physics: BouncingScrollPhysics(),
          padding: EdgeInsets.all(16),
          separatorBuilder: (context, index) => Container(height: 10),
          itemCount: data.length,
          itemBuilder: (context, index) {
            return InterventionCard(workOrder: data[index]);
          },
        );
      },
    );

  }
}
