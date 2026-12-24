import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:gmao_app/models/work_order.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/utils.dart';
import 'package:gmao_app/widgets/FilesWidget.dart';
import 'package:gmao_app/widgets/SignWidget.dart';
import 'package:gmao_app/widgets/detailsWidget.dart';
import 'package:intl/intl.dart';

class InterventionDetails extends StatefulWidget {
  final int workOrderId;
  const InterventionDetails({Key? key, required this.workOrderId}) : super(key: key);

  @override
  State<InterventionDetails> createState() => _InterventionDetailsState();
}

class _InterventionDetailsState extends State<InterventionDetails> {
  int currentPageIndex = 0;
  late Future<WorkOrder> _future;
  WorkOrder? _workOrder;

  File? _pendingPhoto;
  Uint8List? _pendingSignature;
  bool _closing = false;
  final _durationController = TextEditingController();
  final _commentController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  @override
  void dispose() {
    _durationController.dispose();
    _commentController.dispose();
    super.dispose();
  }

  Future<WorkOrder> _load() async {
    var wo = await Network().getWorkOrder(widget.workOrderId);
    if (wo.checklistItems.isEmpty) {
      wo = await Network().initializeChecklist(widget.workOrderId);
    }
    if (wo.actualDuration != null) {
      _durationController.text = wo.actualDuration.toString();
    }
    setState(() => _workOrder = wo);
    return wo;
  }

  Future<void> _handleChecklistChange(ChecklistItem item, bool checked, {double? numericValue, String? passFail}) async {
    try {
      final updated = await Network().updateChecklistItem(item.id, checked, numericValue: numericValue, passFail: passFail);
      setState(() {
        item.checked = updated.checked;
        item.numericValue = updated.numericValue;
        item.passFail = updated.passFail;
      });
    } catch (e) {
      if (!mounted) return;
      Utils.showSnackBar(context, e.toString());
    }
  }

  Future<void> _submitClose() async {
    final wo = _workOrder;
    if (wo == null) return;
    if (!wo.checklistComplete) {
      Utils.showSnackBar(context, "Complétez toute la checklist avant de clôturer l'intervention.");
      return;
    }
    if (_pendingSignature == null) {
      Utils.showSnackBar(context, 'La signature est requise pour clôturer.');
      return;
    }
    final duration = double.tryParse(_durationController.text.replaceAll(',', '.'));
    if (duration == null || duration <= 0) {
      Utils.showSnackBar(context, 'Indiquez une durée de travail valide (en heures).');
      return;
    }

    setState(() => _closing = true);
    try {
      await Network().closeWorkOrder(
        wo.id,
        actualDuration: duration,
        signaturePng: _pendingSignature!,
        comment: _commentController.text,
        photo: _pendingPhoto,
      );
      if (!mounted) return;
      Utils.showSnackBar(context, 'Intervention clôturée avec succès.');
      Navigator.of(context).pop(true);
    } catch (e) {
      if (!mounted) return;
      Utils.showSnackBar(context, e.toString());
    } finally {
      if (mounted) setState(() => _closing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
        appBar: AppBar(
          title: Text("Intervention n° " + widget.workOrderId.toString()),
        ),
        body: FutureBuilder<WorkOrder>(
          future: _future,
          builder: (context, snapshot) {
            if (snapshot.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (snapshot.hasError || _workOrder == null) {
              return Center(
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Text("${snapshot.error}", style: TextStyle(color: Colors.red)),
                ),
              );
            }
            final wo = _workOrder!;
            final tabs = [
              DetailsWidget(workOrder: wo, readOnly: wo.isClosed, onChecklistChange: _handleChecklistChange),
              FilesWidget(initialFile: _pendingPhoto, onPhotoSelected: (f) => setState(() => _pendingPhoto = f)),
              SignWidget(initialSignature: _pendingSignature, onSignatureChanged: (s) => setState(() => _pendingSignature = s)),
            ];
            return SingleChildScrollView(
              child: Column(
                children: [
                  Container(
                    width: MediaQuery.of(context).size.width,
                    height: 40,
                    decoration: BoxDecoration(
                        gradient: LinearGradient(
                            begin: Alignment.topLeft,
                            end: Alignment.bottomRight,
                            stops: [0.0, 1.0],
                            colors: [
                              Theme.of(context).primaryColor.withOpacity(0.2),
                              Theme.of(context).primaryColor.withOpacity(0.5),
                            ]
                        )
                    ),
                    child: Center(
                      child: Text(
                        wo.title,
                        style: TextStyle(
                          color: Colors.black,
                          fontSize: 19,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ),
                  Container(
                    color: Colors.black38,
                    height: 2,
                    width: MediaQuery.of(context).size.width,
                  ),
                  Container(
                    width: MediaQuery.of(context).size.width,
                    height: 100,
                    child: Row(
                      children: [
                        Container(
                          height: 100,
                          width: 10,
                          color: Theme.of(context).primaryColor,
                        ),
                        Expanded(
                          child: Container(
                            margin: EdgeInsets.all(20),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  wo.equipment.name,
                                  style: TextStyle(
                                    color: Colors.black,
                                    fontSize: 19,
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),
                                SizedBox(height: 10,),
                                Text(
                                  DateFormat('dd/MM/yyyy HH:mm').format(wo.scheduledDate),
                                  style: TextStyle(
                                    fontSize: 15,
                                    color: Colors.grey.shade700,
                                  ),
                                )
                              ],
                            ),
                          ),
                        ),
                        Expanded(child: Container(
                          margin: EdgeInsets.all(18),
                          child: Column(
                            children: [
                              Text(
                                wo.priority.toUpperCase(),
                                style: TextStyle(
                                  color: Colors.orange[800],
                                  fontSize: 17,
                                ),
                              ),
                              SizedBox(height: 11,),
                              Text(
                                wo.status,
                                style: TextStyle(
                                  fontSize: 15,
                                  color: Colors.grey.shade700,
                                ),
                              )
                            ],
                          ),
                        ))
                      ],
                    ),
                  ),
                  Container(
                    color: Colors.black38,
                    height: 2,
                    width: MediaQuery.of(context).size.width,
                  ),
                  NavigationBar(
                    onDestinationSelected: (int index) {
                      setState(() {
                        currentPageIndex = index;
                      });
                    },
                    selectedIndex: currentPageIndex,
                    destinations: const <Widget>[
                      NavigationDestination(
                        icon: Icon(Icons.info_outline),
                        label: 'Details',
                      ),
                      NavigationDestination(
                        icon: Icon(Icons.attach_file_outlined),
                        label: 'Fichiers',
                      ),
                      NavigationDestination(
                        icon: Icon(Icons.check),
                        label: 'Signature',
                      ),
                    ],
                  ),
                  Container(
                    color: Colors.black38,
                    height: 2,
                    width: MediaQuery.of(context).size.width,
                  ),
                  tabs[currentPageIndex],
                  if (!wo.isClosed) ...[
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
                      child: Column(
                        children: [
                          TextField(
                            controller: _durationController,
                            keyboardType: TextInputType.numberWithOptions(decimal: true),
                            decoration: InputDecoration(labelText: 'Durée travaillée (heures)'),
                          ),
                          SizedBox(height: 10),
                          TextField(
                            controller: _commentController,
                            maxLines: 3,
                            decoration: InputDecoration(labelText: 'Commentaire de clôture'),
                          ),
                          SizedBox(height: 16),
                          ElevatedButton(
                            style: ElevatedButton.styleFrom(backgroundColor: Colors.blue.shade700),
                            onPressed: _closing ? null : _submitClose,
                            child: Padding(
                              padding: const EdgeInsets.all(10),
                              child: _closing
                                  ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2.5))
                                  : Text("Clôturer l'intervention", style: TextStyle(color: Colors.white, fontSize: 16)),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ] else
                    Padding(
                      padding: const EdgeInsets.all(20),
                      child: Text(
                        'Intervention clôturée' + (wo.closedAt != null ? ' le ' + DateFormat('dd/MM/yyyy HH:mm').format(wo.closedAt!) : '') + '.',
                        style: TextStyle(color: Colors.green.shade700, fontWeight: FontWeight.w600),
                      ),
                    ),
                  SizedBox(height: 20),
                ],
              ),
            );
          },
        ),
    );
  }
}
