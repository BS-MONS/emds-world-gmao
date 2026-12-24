import 'package:flutter/material.dart';

import 'package:date_picker_timeline/date_picker_timeline.dart';
import 'package:gmao_app/theme.dart';
import 'package:gmao_app/widgets/drawerrNavigationWidget.dart';
import 'package:intl/intl.dart';

import 'package:gmao_app/widgets/listOfInterventions.dart';



class ManageInterventions extends StatefulWidget {


  @override
  State<ManageInterventions> createState() => _ManageInterventionsState();
}

class _ManageInterventionsState extends State<ManageInterventions> {
  DateTime _selectedDate = DateTime.now();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Interventions'),
        leading: Builder(
          builder: (context) => IconButton(
            icon: const Icon(Icons.menu),
            onPressed: () {
              Scaffold.of(context).openDrawer();
            },
          ),
        ),
      ),
      drawer: DrawerNavigation(),
      body: Column(
        children: [
          Container(
            color: Colors.white,
            padding: const EdgeInsets.only(top: 8, bottom: 4),
            child: DatePicker(
              DateTime.utc(_selectedDate.year, _selectedDate.month - 1, _selectedDate.day),
              initialSelectedDate: DateTime.now(),
              selectionColor: AppColors.primary,
              selectedTextColor: Colors.white,
              deactivatedColor: Colors.grey.shade400,
              locale: "fr_Fr",
              onDateChange: (dateChanged) {
                setState(() {
                  _selectedDate = dateChanged;
                });
              },
            ),
          ),
          Container(
            width: double.infinity,
            color: AppColors.primary.withOpacity(0.06),
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
            child: Row(
              children: [
                Icon(Icons.calendar_month_outlined, color: AppColors.primary, size: 20),
                const SizedBox(width: 10),
                Text(
                  DateFormat('EEEE dd MMMM yyyy', 'fr_FR').format(_selectedDate),
                  style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15),
                ),
              ],
            ),
          ),
          Expanded(child: ListOfInterventions(date: _selectedDate)),
        ],
      ),
    );
  }


}
