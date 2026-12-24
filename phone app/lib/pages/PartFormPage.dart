import 'package:flutter/material.dart';
import 'package:gmao_app/models/equipment.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/utils.dart';

/// Create form for backend/app/routers/parts.py POST / (Admin/Manager only).
class PartFormPage extends StatefulWidget {
  const PartFormPage({Key? key}) : super(key: key);

  @override
  State<PartFormPage> createState() => _PartFormPageState();
}

class _PartFormPageState extends State<PartFormPage> {
  final _formKey = GlobalKey<FormState>();
  final _codeController = TextEditingController();
  final _nameController = TextEditingController();
  final _locationController = TextEditingController();
  final _quantityController = TextEditingController(text: '0');
  final _minStockController = TextEditingController(text: '5');
  final _maxStockController = TextEditingController(text: '100');
  final _priceController = TextEditingController(text: '0');
  final _leadTimeController = TextEditingController(text: '5');
  int? _supplierId;
  bool _saving = false;
  late Future<List<Supplier>> _suppliersFuture;

  @override
  void initState() {
    super.initState();
    _suppliersFuture = Network().getSuppliers();
  }

  @override
  void dispose() {
    _codeController.dispose();
    _nameController.dispose();
    _locationController.dispose();
    _quantityController.dispose();
    _minStockController.dispose();
    _maxStockController.dispose();
    _priceController.dispose();
    _leadTimeController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    final minStock = int.tryParse(_minStockController.text) ?? 5;
    final maxStock = int.tryParse(_maxStockController.text) ?? 100;
    if (maxStock < minStock) {
      Utils.showSnackBar(context, 'Le stock max doit être supérieur ou égal au seuil minimum.');
      return;
    }
    setState(() => _saving = true);
    try {
      await Network().createSparePart({
        'code': _codeController.text.trim().toUpperCase(),
        'name': _nameController.text.trim(),
        'location': _locationController.text.trim().isEmpty ? null : _locationController.text.trim(),
        'quantity': int.tryParse(_quantityController.text) ?? 0,
        'min_stock': minStock,
        'max_stock': maxStock,
        'price': double.tryParse(_priceController.text.replaceAll(',', '.')) ?? 0.0,
        'lead_time': int.tryParse(_leadTimeController.text) ?? 5,
        'supplier_id': _supplierId,
      });
      if (!mounted) return;
      Navigator.pop(context, true);
    } catch (e) {
      if (!mounted) return;
      Utils.showSnackBar(context, e.toString());
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Nouvelle pièce'),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              controller: _codeController,
              decoration: const InputDecoration(labelText: 'Code'),
              validator: (v) => (v == null || v.trim().isEmpty) ? 'Champ requis' : null,
            ),
            TextFormField(
              controller: _nameController,
              decoration: const InputDecoration(labelText: 'Nom'),
              validator: (v) => (v == null || v.trim().isEmpty) ? 'Champ requis' : null,
            ),
            TextFormField(controller: _locationController, decoration: const InputDecoration(labelText: 'Emplacement')),
            FutureBuilder<List<Supplier>>(
              future: _suppliersFuture,
              builder: (context, snapshot) {
                final suppliers = snapshot.data ?? [];
                return DropdownButtonFormField<int>(
                  value: _supplierId,
                  decoration: const InputDecoration(labelText: 'Fournisseur'),
                  items: suppliers.map((s) => DropdownMenuItem(value: s.id, child: Text(s.name))).toList(),
                  onChanged: (v) => setState(() => _supplierId = v),
                );
              },
            ),
            TextFormField(
              controller: _quantityController,
              decoration: const InputDecoration(labelText: 'Quantité initiale'),
              keyboardType: TextInputType.number,
            ),
            TextFormField(
              controller: _minStockController,
              decoration: const InputDecoration(labelText: "Seuil d'alerte (stock min)"),
              keyboardType: TextInputType.number,
            ),
            TextFormField(
              controller: _maxStockController,
              decoration: const InputDecoration(labelText: 'Stock maximum'),
              keyboardType: TextInputType.number,
            ),
            TextFormField(
              controller: _priceController,
              decoration: const InputDecoration(labelText: 'Prix unitaire (EUR)'),
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
            ),
            TextFormField(
              controller: _leadTimeController,
              decoration: const InputDecoration(labelText: 'Délai de livraison (jours)'),
              keyboardType: TextInputType.number,
            ),
            const SizedBox(height: 20),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: Colors.blue.shade700),
              onPressed: _saving ? null : _submit,
              child: Padding(
                padding: const EdgeInsets.all(10),
                child: _saving
                    ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2.5))
                    : const Text('Ajouter au stock'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
