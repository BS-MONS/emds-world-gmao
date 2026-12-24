import 'package:flutter/material.dart';
import 'package:gmao_app/models/work_order.dart';
import 'package:intl/intl.dart';

/// Real intervention details + checklist execution, driven entirely by the
/// backend's WorkOrder/ChecklistItem data (backend/app/schemas/schemas.py).
/// There is no "client" concept in this CMMS — work orders are tied to
/// equipment, not customer visits — so this replaces the old mock
/// client/address section with equipment info and the actual checklist.
class DetailsWidget extends StatefulWidget {
  final WorkOrder workOrder;
  final bool readOnly;
  final Future<void> Function(ChecklistItem item, bool checked, {double? numericValue, String? passFail}) onChecklistChange;

  const DetailsWidget({
    Key? key,
    required this.workOrder,
    required this.onChecklistChange,
    this.readOnly = false,
  }) : super(key: key);

  @override
  State<DetailsWidget> createState() => _DetailsWidgetState();
}

class _DetailsWidgetState extends State<DetailsWidget> {
  final Map<int, TextEditingController> _numberControllers = {};

  TextEditingController _controllerFor(ChecklistItem item) {
    return _numberControllers.putIfAbsent(
      item.id,
      () => TextEditingController(text: item.numericValue?.toString() ?? ''),
    );
  }

  @override
  void dispose() {
    for (final c in _numberControllers.values) {
      c.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final wo = widget.workOrder;
    final _width = MediaQuery.of(context).size.width;
    return Container(
      margin: EdgeInsets.only(top: 5),
      width: _width,
      child: Column(
        children: [
          Column(
            children: [
              Container(
                padding: EdgeInsets.only(top: 4,bottom: 4),
                width: _width*0.90,
                color: Colors.blue,
                child: Center(
                  child: Text("Équipement", style: TextStyle(color: Colors.white, fontWeight: FontWeight.w500, fontSize: 19)),
                ),
              ),
              Container(
                margin: EdgeInsets.only(left: 20, top: 7, right: 20, bottom: 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text("-Machine : " + wo.equipment.name + " (" + wo.equipment.code + ")", style: TextStyle(color: Colors.grey.shade600)),
                    SizedBox(height: 5),
                    Text("-Priorité : " + wo.priority, style: TextStyle(color: Colors.grey.shade600)),
                    SizedBox(height: 5),
                    Text("-Prévue le : " + DateFormat('dd/MM/yyyy à HH:mm').format(wo.scheduledDate), style: TextStyle(color: Colors.grey.shade600)),
                    if (wo.estimatedDuration != null) ...[
                      SizedBox(height: 5),
                      Text("-Durée estimée : " + wo.estimatedDuration.toString() + " h", style: TextStyle(color: Colors.grey.shade600)),
                    ],
                    if ((wo.description ?? '').trim().isNotEmpty) ...[
                      SizedBox(height: 8),
                      Text("-Description :", style: TextStyle(color: Colors.grey.shade600)),
                      Text(wo.description!, style: TextStyle(color: Colors.grey.shade800)),
                    ],
                  ],
                ),
              ),
            ],
          ),
          Column(
            children: [
              Container(
                padding: EdgeInsets.only(top: 4,bottom: 4),
                width: _width*0.90,
                color: Colors.blue,
                child: Center(
                  child: Text("Checklist", style: TextStyle(color: Colors.white, fontWeight: FontWeight.w500, fontSize: 19)),
                ),
              ),
              SizedBox(height: 8),
              ...wo.actionableItems.map((item) => _buildChecklistRow(context, item)),
              if (wo.actionableItems.isEmpty)
                Padding(
                  padding: const EdgeInsets.all(16),
                  child: Text('Aucun élément de checklist.', style: TextStyle(color: Colors.grey.shade600)),
                ),
            ],
          ),
          SizedBox(height: 10),
        ],
      ),
    );
  }

  Widget _buildChecklistRow(BuildContext context, ChecklistItem item) {
    return Container(
      margin: EdgeInsets.symmetric(horizontal: 15, vertical: 6),
      padding: EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        border: Border.all(color: Colors.grey.shade300),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Checkbox(
                value: item.checked,
                onChanged: widget.readOnly
                    ? null
                    : (value) async {
                        final newValue = value ?? false;
                        setState(() => item.checked = newValue);
                        await widget.onChecklistChange(item, newValue);
                      },
              ),
              Expanded(child: Text(item.description)),
            ],
          ),
          if (item.checked && item.type == 'number')
            Padding(
              padding: const EdgeInsets.only(left: 40, right: 10, bottom: 8),
              child: TextField(
                controller: _controllerFor(item),
                enabled: !widget.readOnly,
                keyboardType: TextInputType.numberWithOptions(decimal: true),
                decoration: InputDecoration(
                  labelText: 'Mesure' + (item.numericUnit != null ? ' (${item.numericUnit})' : ''),
                ),
                onSubmitted: (value) async {
                  final parsed = double.tryParse(value.replaceAll(',', '.'));
                  if (parsed == null) return;
                  setState(() => item.numericValue = parsed);
                  await widget.onChecklistChange(item, true, numericValue: parsed);
                },
              ),
            ),
          if (item.checked && item.type == 'pass_fail')
            Padding(
              padding: const EdgeInsets.only(left: 40, right: 10, bottom: 8),
              child: Row(
                children: [
                  ElevatedButton(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: item.passFail == 'Pass' ? Colors.green : Colors.grey.shade300,
                    ),
                    onPressed: widget.readOnly
                        ? null
                        : () async {
                            setState(() => item.passFail = 'Pass');
                            await widget.onChecklistChange(item, true, passFail: 'Pass');
                          },
                    child: Text('OK', style: TextStyle(color: item.passFail == 'Pass' ? Colors.white : Colors.black)),
                  ),
                  SizedBox(width: 10),
                  ElevatedButton(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: item.passFail == 'Fail' ? Colors.red : Colors.grey.shade300,
                    ),
                    onPressed: widget.readOnly
                        ? null
                        : () async {
                            setState(() => item.passFail = 'Fail');
                            await widget.onChecklistChange(item, true, passFail: 'Fail');
                          },
                    child: Text('Échec', style: TextStyle(color: item.passFail == 'Fail' ? Colors.white : Colors.black)),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }
}
