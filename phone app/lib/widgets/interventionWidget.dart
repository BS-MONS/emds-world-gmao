import 'package:flutter/material.dart';
import 'package:flutter_slidable/flutter_slidable.dart';
import 'package:gmao_app/models/work_order.dart';
import 'package:gmao_app/pages/InterventionDetails.dart';
import 'package:intl/intl.dart';


class InterventionCard extends StatelessWidget {

  final WorkOrder workOrder;
  const InterventionCard({Key? key , required this.workOrder}) : super(key: key);

  Color _statusColor() {
    switch (workOrder.status) {
      case 'Terminée':
        return Colors.green;
      case 'En cours':
        return Colors.orange;
      case 'Assignée':
        return Colors.blue;
      default:
        return Colors.grey.shade600;
    }
  }

  @override
  Widget build(BuildContext context) => ClipRRect(
    borderRadius: BorderRadius.circular(16),
    child: Slidable(
      startActionPane: ActionPane(
          key: Key(workOrder.id.toString()),
          motion: ScrollMotion(),
          children: [
            SlidableAction(
              onPressed: ((BuildContext context) {  _openDetails(context);}),
              backgroundColor: Colors.blue.shade400,
              foregroundColor: Colors.white,
              icon: Icons.info,
              label: 'Infos',
            ),
          ]
      ),
      child: buildIntervention(context),
    ),
  );

  Widget buildIntervention(BuildContext context) => InkWell(
    onTap: () => _openDetails(context),
    child: Container(
    margin: EdgeInsets.all(10),
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(20),
      boxShadow: [
        BoxShadow(
          color: Colors.blue,
          spreadRadius: 2,
        )
      ]

    ),
    padding: EdgeInsets.all(20),
    child: Row(
      children: [

        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                "Ordre de travail #" + workOrder.id.toString(),
                style: TextStyle(
                  fontSize: 15,
                  color: Colors.grey,
                ),
              ),
              SizedBox(height: 10,),
              Text(
                workOrder.title,
                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  color: Theme.of(context).primaryColor,
                  fontSize: 20,
                ),
              ),
              SizedBox(height: 2,),
              Text(
                workOrder.equipment.name + " (" + workOrder.equipment.code + ")",
                style: TextStyle(
                  fontSize: 16,
                  color: Colors.black,
                ),
              ),
              SizedBox(height: 12,),
              Text(
                  DateFormat.jm().format(workOrder.scheduledDate),
                style: TextStyle(
                  fontSize: 15,
                  color: Colors.grey.shade700,
                ),
              )

            ],
          ),
        ),
        SizedBox(width: 12,),
        Container(
          padding: EdgeInsets.symmetric(horizontal: 10, vertical: 5),
          decoration: BoxDecoration(
            color: _statusColor().withOpacity(0.15),
            borderRadius: BorderRadius.circular(20),
          ),
          child: Text(
            workOrder.status,
            style: TextStyle(color: _statusColor(), fontWeight: FontWeight.w600, fontSize: 12),
          ),
        ),

      ],
    ),
  ),
  );
  void _openDetails(BuildContext context) => Navigator.of(context).push(
    MaterialPageRoute(
      builder: (context) => InterventionDetails(workOrderId: workOrder.id),
    ),
  );
}
