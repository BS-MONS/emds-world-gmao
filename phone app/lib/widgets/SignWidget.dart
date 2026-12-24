import 'dart:typed_data';

import 'package:flutter/material.dart';

import 'package:signature/signature.dart';

/// Captures the technician's signature and hands the exported PNG bytes back
/// up to InterventionDetails, which sends them (base64-encoded) as the
/// `signature` field on POST /work-orders/{id}/close.
class SignWidget extends StatefulWidget {
  final Uint8List? initialSignature;
  final ValueChanged<Uint8List?> onSignatureChanged;

  const SignWidget({Key? key, required this.onSignatureChanged, this.initialSignature}) : super(key: key);

  @override
  _SignWidgetState createState() => _SignWidgetState();
}

class _SignWidgetState extends State<SignWidget> {
  late SignatureController controller;
  Uint8List? _captured;

  @override
  void initState() {
    super.initState();
    _captured = widget.initialSignature;
    controller = SignatureController(
      penStrokeWidth: 5,
      penColor: Colors.blue.shade700,
    );
  }

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Container(
    child: Column(
      children: [
        if (_captured != null)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Column(
              children: [
                const Text('Signature enregistrée pour cette clôture :', style: TextStyle(color: Colors.green)),
                const SizedBox(height: 8),
                Container(
                  decoration: BoxDecoration(border: Border.all(color: Colors.grey.shade300)),
                  child: Image.memory(_captured!, height: 120),
                ),
              ],
            ),
          ),
        Container(
          width: MediaQuery.of(context).size.width,
          child: Signature(
            controller: controller,
            backgroundColor: Colors.white,
            height: 250,

          ),
        ),
        Container(
            width: MediaQuery.of(context).size.width,
            child: buildButtons(context)
        ),

      ],
    ),
  );



  Widget buildButtons(BuildContext context) => Container(
    height: 100,

    child: Row(
      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
      children: <Widget>[
        buildCheck(context),
        buildClear(),
      ],
    ),
  );

  Widget buildCheck(BuildContext context) => IconButton(
    iconSize: 36,
    icon: Icon(Icons.check, color: Colors.green),
    tooltip: 'Valider la signature',
    onPressed: () async {
      if (controller.isNotEmpty) {
        final signature = await exportSignature();
        if (signature != null) {
          setState(() => _captured = signature);
          widget.onSignatureChanged(signature);
        }
      }
    },
  );

  Widget buildClear() => IconButton(
    iconSize: 36,
    icon: Icon(Icons.clear, color: Colors.red),
    tooltip: 'Effacer',
    onPressed: () {
      controller.clear();
      setState(() => _captured = null);
      widget.onSignatureChanged(null);
    },
  );

  Future<Uint8List?> exportSignature() async {
    final exportController = SignatureController(
      penStrokeWidth: 2,
      penColor: Colors.black,
      exportBackgroundColor: Colors.white,
      points: controller.points,
    );

    final signature = await exportController.toPngBytes();
    exportController.dispose();

    return signature;
  }


}
