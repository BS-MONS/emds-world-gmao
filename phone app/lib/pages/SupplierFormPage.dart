import 'package:flutter/material.dart';
import 'package:gmao_app/models/equipment.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/utils.dart';

/// Create/edit form for backend/app/routers/suppliers.py POST/PUT (Admin/Manager only).
class SupplierFormPage extends StatefulWidget {
  final Supplier? supplier;
  const SupplierFormPage({Key? key, this.supplier}) : super(key: key);

  @override
  State<SupplierFormPage> createState() => _SupplierFormPageState();
}

class _SupplierFormPageState extends State<SupplierFormPage> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _addressController = TextEditingController();
  final _contactController = TextEditingController();
  final _emailController = TextEditingController();
  final _phoneController = TextEditingController();
  final _websiteController = TextEditingController();
  final _deliveryTimeController = TextEditingController(text: '7');
  bool _saving = false;

  bool get _isEdit => widget.supplier != null;

  @override
  void initState() {
    super.initState();
    final s = widget.supplier;
    if (s != null) {
      _nameController.text = s.name;
      _addressController.text = s.address ?? '';
      _contactController.text = s.contactName ?? '';
      _emailController.text = s.email ?? '';
      _phoneController.text = s.phone ?? '';
      _websiteController.text = s.website ?? '';
      _deliveryTimeController.text = (s.deliveryTime ?? 7).toString();
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    _addressController.dispose();
    _contactController.dispose();
    _emailController.dispose();
    _phoneController.dispose();
    _websiteController.dispose();
    _deliveryTimeController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _saving = true);
    final payload = {
      'name': _nameController.text.trim(),
      'address': _addressController.text.trim().isEmpty ? null : _addressController.text.trim(),
      'contact_name': _contactController.text.trim().isEmpty ? null : _contactController.text.trim(),
      'email': _emailController.text.trim().isEmpty ? null : _emailController.text.trim(),
      'phone': _phoneController.text.trim().isEmpty ? null : _phoneController.text.trim(),
      'website': _websiteController.text.trim().isEmpty ? null : _websiteController.text.trim(),
      'delivery_time': int.tryParse(_deliveryTimeController.text) ?? 7,
    };
    try {
      if (_isEdit) {
        await Network().updateSupplier(widget.supplier!.id, payload);
      } else {
        await Network().createSupplier(payload);
      }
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
        title: Text(_isEdit ? 'Modifier le fournisseur' : 'Nouveau fournisseur'),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              controller: _nameController,
              decoration: const InputDecoration(labelText: 'Nom'),
              validator: (v) => (v == null || v.trim().isEmpty) ? 'Champ requis' : null,
            ),
            TextFormField(controller: _addressController, decoration: const InputDecoration(labelText: 'Adresse')),
            TextFormField(controller: _contactController, decoration: const InputDecoration(labelText: 'Contact')),
            TextFormField(controller: _emailController, decoration: const InputDecoration(labelText: 'Email')),
            TextFormField(controller: _phoneController, decoration: const InputDecoration(labelText: 'Téléphone')),
            TextFormField(controller: _websiteController, decoration: const InputDecoration(labelText: 'Site web')),
            TextFormField(
              controller: _deliveryTimeController,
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
                    : Text(_isEdit ? 'Enregistrer' : 'Créer'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
