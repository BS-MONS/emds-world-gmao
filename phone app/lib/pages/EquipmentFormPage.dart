import 'package:flutter/material.dart';
import 'package:gmao_app/models/equipment.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/utils.dart';

/// Create/edit form for backend/app/routers/equipments.py POST & PUT.
/// Covers the core fields (name, code, status, model, manufacturer,
/// category/department/location, description) — not every field the web
/// app's equipment form has (e.g. photo upload, documents, spare-parts
/// linking are managed from the web app).
class EquipmentFormPage extends StatefulWidget {
  final Equipment? equipment;
  const EquipmentFormPage({Key? key, this.equipment}) : super(key: key);

  @override
  State<EquipmentFormPage> createState() => _EquipmentFormPageState();
}

class _EquipmentFormPageState extends State<EquipmentFormPage> {
  final _formKey = GlobalKey<FormState>();
  final _codeController = TextEditingController();
  final _nameController = TextEditingController();
  final _modelController = TextEditingController();
  final _manufacturerController = TextEditingController();
  final _descriptionController = TextEditingController();
  String _status = 'En marche';
  int? _categoryId;
  int? _departmentId;
  int? _locationId;
  bool _saving = false;

  late Future<List<List<NamedRef>>> _metadataFuture;

  bool get _isEdit => widget.equipment != null;

  static const _statuses = ['En marche', 'En maintenance', 'En panne', 'Hors service'];

  @override
  void initState() {
    super.initState();
    _metadataFuture = Future.wait([Network().getCategories(), Network().getDepartments(), Network().getLocations()]);
    final eq = widget.equipment;
    if (eq != null) {
      _codeController.text = eq.code;
      _nameController.text = eq.name;
      _modelController.text = eq.model ?? '';
      _manufacturerController.text = eq.manufacturer ?? '';
      _descriptionController.text = eq.description ?? '';
      _status = eq.status;
      _categoryId = eq.categoryId ?? eq.category?.id;
      _departmentId = eq.departmentId ?? eq.department?.id;
      _locationId = eq.locationId ?? eq.location?.id;
    }
  }

  @override
  void dispose() {
    _codeController.dispose();
    _nameController.dispose();
    _modelController.dispose();
    _manufacturerController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _saving = true);
    final payload = {
      'name': _nameController.text.trim(),
      'model': _modelController.text.trim().isEmpty ? null : _modelController.text.trim(),
      'manufacturer': _manufacturerController.text.trim().isEmpty ? null : _manufacturerController.text.trim(),
      'description': _descriptionController.text.trim().isEmpty ? null : _descriptionController.text.trim(),
      'status': _status,
      'category_id': _categoryId,
      'department_id': _departmentId,
      'location_id': _locationId,
      if (!_isEdit) 'equipment_id': _codeController.text.trim(),
    };
    try {
      if (_isEdit) {
        await Network().updateEquipment(widget.equipment!.id, payload);
      } else {
        await Network().createEquipment(payload);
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
        title: Text(_isEdit ? "Modifier l'équipement" : 'Nouvel équipement'),
      ),
      body: FutureBuilder<List<List<NamedRef>>>(
        future: _metadataFuture,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return Center(child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)));
          }
          final categories = snapshot.data![0];
          final departments = snapshot.data![1];
          final locations = snapshot.data![2];
          // Guard against a stale FK (id no longer present in the fetched
          // list) crashing the dropdown, which requires its value to match
          // one of its items exactly.
          if (_categoryId != null && !categories.any((c) => c.id == _categoryId)) _categoryId = null;
          if (_departmentId != null && !departments.any((d) => d.id == _departmentId)) _departmentId = null;
          if (_locationId != null && !locations.any((l) => l.id == _locationId)) _locationId = null;
          return Form(
            key: _formKey,
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                if (!_isEdit)
                  TextFormField(
                    controller: _codeController,
                    decoration: const InputDecoration(labelText: 'Code équipement (ex: EQ-010)'),
                    validator: (v) => (v == null || v.trim().isEmpty) ? 'Champ requis' : null,
                  ),
                TextFormField(
                  controller: _nameController,
                  decoration: const InputDecoration(labelText: 'Nom'),
                  validator: (v) => (v == null || v.trim().isEmpty) ? 'Champ requis' : null,
                ),
                TextFormField(controller: _modelController, decoration: const InputDecoration(labelText: 'Modèle')),
                TextFormField(controller: _manufacturerController, decoration: const InputDecoration(labelText: 'Fabricant')),
                DropdownButtonFormField<String>(
                  value: _status,
                  decoration: const InputDecoration(labelText: 'Statut'),
                  // Some legacy/imported equipment carries a status outside the
                  // usual set (e.g. "Non renseigné") — include it so the
                  // dropdown doesn't crash on a value with no matching item.
                  items: {..._statuses, _status}.map((s) => DropdownMenuItem(value: s, child: Text(s))).toList(),
                  onChanged: (v) => setState(() => _status = v ?? _status),
                ),
                DropdownButtonFormField<int>(
                  value: _categoryId,
                  decoration: const InputDecoration(labelText: 'Catégorie'),
                  items: categories.map((c) => DropdownMenuItem(value: c.id, child: Text(c.name))).toList(),
                  onChanged: (v) => setState(() => _categoryId = v),
                ),
                DropdownButtonFormField<int>(
                  value: _departmentId,
                  decoration: const InputDecoration(labelText: 'Département'),
                  items: departments.map((d) => DropdownMenuItem(value: d.id, child: Text(d.name))).toList(),
                  onChanged: (v) => setState(() => _departmentId = v),
                ),
                DropdownButtonFormField<int>(
                  value: _locationId,
                  decoration: const InputDecoration(labelText: 'Emplacement'),
                  items: locations.map((l) => DropdownMenuItem(value: l.id, child: Text(l.name))).toList(),
                  onChanged: (v) => setState(() => _locationId = v),
                ),
                TextFormField(
                  controller: _descriptionController,
                  decoration: const InputDecoration(labelText: 'Description'),
                  maxLines: 3,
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
          );
        },
      ),
    );
  }
}
