import 'package:flutter/material.dart';
import 'package:gmao_app/models/purchase_order.dart';
import 'package:gmao_app/models/spare_part.dart';
import 'package:gmao_app/pages/PartFormPage.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/utils.dart';

/// Mirrors frontend/src/components/Inventory.tsx: a Stock tab (spare parts,
/// quantity adjust) and a Purchases tab (purchase-order status workflow).
class InventoryPage extends StatefulWidget {
  const InventoryPage({Key? key}) : super(key: key);

  @override
  State<InventoryPage> createState() => _InventoryPageState();
}

class _InventoryPageState extends State<InventoryPage> with SingleTickerProviderStateMixin {
  late TabController _tabController;
  late Future<List<SparePart>> _partsFuture;
  late Future<List<PurchaseOrder>> _ordersFuture;
  String? _role;
  final _searchController = TextEditingController();

  static const _workflow = ['Besoin', 'Approbation', 'Commandé', 'Livré', 'Installé'];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
    _tabController.addListener(() => setState(() {}));
    _partsFuture = Network().getSpareParts();
    _ordersFuture = Network().getPurchaseOrders();
    Network().currentRole().then((r) => setState(() => _role = r));
  }

  @override
  void dispose() {
    _tabController.dispose();
    _searchController.dispose();
    super.dispose();
  }

  bool get _canManage => _role == 'Admin' || _role == 'Responsable Maintenance';

  void _reloadParts() {
    final future = Network().getSpareParts();
    setState(() { _partsFuture = future; });
  }

  void _reloadOrders() {
    final future = Network().getPurchaseOrders();
    setState(() { _ordersFuture = future; });
  }

  Future<void> _adjustStock(SparePart part, int offset) async {
    final newQty = (part.quantity + offset).clamp(0, 1 << 30);
    try {
      await Network().updateStock(part.id, newQty);
      _reloadParts();
    } catch (e) {
      Utils.showSnackBar(context, e.toString());
    }
  }

  Future<void> _deletePart(SparePart part) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text('Supprimer ${part.name} ?'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Annuler')),
          TextButton(onPressed: () => Navigator.pop(context, true), child: const Text('Supprimer', style: TextStyle(color: Colors.red))),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      await Network().deleteSparePart(part.id);
      _reloadParts();
    } catch (e) {
      Utils.showSnackBar(context, e.toString());
    }
  }

  String? _nextStatus(String current) {
    final idx = _workflow.indexOf(current);
    if (idx == -1 || idx == _workflow.length - 1) return null;
    return _workflow[idx + 1];
  }

  Future<void> _advanceOrder(PurchaseOrder order) async {
    final next = _nextStatus(order.status);
    if (next == null) return;
    try {
      await Network().updatePurchaseOrderStatus(order.id, next);
      _reloadOrders();
    } catch (e) {
      Utils.showSnackBar(context, e.toString());
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Stock & Achats'),
        bottom: TabBar(
          controller: _tabController,
          indicatorColor: Colors.white,
          tabs: const [Tab(text: 'Stock'), Tab(text: 'Achats')],
        ),
      ),
      floatingActionButton: _canManage && _tabController.index == 0
          ? FloatingActionButton(
              child: const Icon(Icons.add),
              onPressed: () async {
                final created = await Navigator.push(context, MaterialPageRoute(builder: (_) => PartFormPage()));
                if (created == true) _reloadParts();
              },
            )
          : null,
      body: TabBarView(
        controller: _tabController,
        children: [_buildStockTab(), _buildPurchasesTab()],
      ),
    );
  }

  Widget _buildStockTab() {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(12),
          child: TextField(
            controller: _searchController,
            decoration: InputDecoration(
              prefixIcon: const Icon(Icons.search),
              hintText: 'Rechercher une pièce…',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
            ),
          ),
        ),
        Expanded(
          child: FutureBuilder<List<SparePart>>(
            future: _partsFuture,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Center(child: CircularProgressIndicator());
              }
              if (snapshot.hasError) {
                return Center(child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)));
              }
              final allParts = snapshot.data ?? [];
              return AnimatedBuilder(
                animation: _searchController,
                builder: (context, _) {
                  final query = _searchController.text.toLowerCase();
                  final parts = allParts
                      .where((p) => query.isEmpty || p.name.toLowerCase().contains(query) || p.code.toLowerCase().contains(query))
                      .toList();
                  if (parts.isEmpty) return const Center(child: Text('Aucune pièce trouvée.'));
                  return ListView.builder(
                    itemCount: parts.length,
                    itemBuilder: (context, index) {
                      final part = parts[index];
                      return Card(
                        margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                        child: Padding(
                          padding: const EdgeInsets.all(12),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text(part.name, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                                        Text('${part.code} · ${part.location ?? 'Sans emplacement'}', style: TextStyle(color: Colors.grey.shade600, fontSize: 12)),
                                      ],
                                    ),
                                  ),
                                  Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                    decoration: BoxDecoration(
                                      color: (part.isLow ? Colors.red : Colors.green).withOpacity(0.12),
                                      borderRadius: BorderRadius.circular(20),
                                    ),
                                    child: Text(
                                      part.isLow ? 'Stock bas' : 'Disponible',
                                      style: TextStyle(color: part.isLow ? Colors.red : Colors.green, fontSize: 11, fontWeight: FontWeight.w600),
                                    ),
                                  ),
                                  if (_canManage)
                                    IconButton(icon: const Icon(Icons.delete_outline, color: Colors.red), onPressed: () => _deletePart(part)),
                                ],
                              ),
                              const SizedBox(height: 8),
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Text('${part.price.toStringAsFixed(2)} EUR · fournisseur : ${part.supplier?.name ?? '—'}', style: const TextStyle(fontSize: 12)),
                                  Row(
                                    children: [
                                      IconButton(icon: const Icon(Icons.remove_circle_outline), onPressed: () => _adjustStock(part, -1)),
                                      Text('${part.quantity}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                                      IconButton(icon: const Icon(Icons.add_circle_outline), onPressed: () => _adjustStock(part, 1)),
                                    ],
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      );
                    },
                  );
                },
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildPurchasesTab() {
    return FutureBuilder<List<PurchaseOrder>>(
      future: _ordersFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snapshot.hasError) {
          return Center(child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)));
        }
        final orders = snapshot.data ?? [];
        if (orders.isEmpty) return const Center(child: Text('Aucun bon de commande.'));
        return ListView.builder(
          itemCount: orders.length,
          itemBuilder: (context, index) {
            final order = orders[index];
            final next = _nextStatus(order.status);
            return Card(
              margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('BC ${order.orderNumber}', style: const TextStyle(fontWeight: FontWeight.bold)),
                              Text(order.supplier.name, style: TextStyle(color: Colors.grey.shade600)),
                            ],
                          ),
                        ),
                        Text('${order.totalAmount.toStringAsFixed(2)} EUR', style: const TextStyle(fontWeight: FontWeight.bold)),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Wrap(
                      spacing: 6,
                      children: _workflow.map((step) {
                        final done = _workflow.indexOf(order.status) >= _workflow.indexOf(step);
                        return Chip(
                          label: Text(step, style: TextStyle(fontSize: 11, color: done ? Colors.white : Colors.black87)),
                          backgroundColor: done ? Colors.blue[700] : Colors.grey.shade200,
                        );
                      }).toList(),
                    ),
                    const SizedBox(height: 6),
                    Text('${order.items.length} article(s)', style: const TextStyle(fontSize: 12)),
                    if (_canManage && next != null)
                      Align(
                        alignment: Alignment.centerRight,
                        child: TextButton(
                          onPressed: () => _advanceOrder(order),
                          child: Text('$next →'),
                        ),
                      ),
                  ],
                ),
              ),
            );
          },
        );
      },
    );
  }
}
