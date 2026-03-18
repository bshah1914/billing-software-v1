import 'package:flutter/material.dart';
import '../models/client.dart';
import '../services/client_service.dart';
import '../utils/api_client.dart';
import '../utils/constants.dart';
import '../widgets/client_card.dart';
import '../widgets/empty_state.dart';
import '../widgets/loading_shimmer.dart';
import 'client_form_screen.dart';

class ClientsScreen extends StatefulWidget {
  const ClientsScreen({super.key});

  @override
  State<ClientsScreen> createState() => _ClientsScreenState();
}

class _ClientsScreenState extends State<ClientsScreen> {
  final ClientService _clientService = ClientService();
  final TextEditingController _searchController = TextEditingController();
  final ScrollController _scrollController = ScrollController();

  List<Client> _clients = [];
  bool _isLoading = true;
  bool _isLoadingMore = false;
  String? _error;
  int _currentPage = 1;
  bool _hasMore = true;

  @override
  void initState() {
    super.initState();
    _loadClients();
    _scrollController.addListener(_onScroll);
  }

  @override
  void dispose() {
    _searchController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  void _onScroll() {
    if (_scrollController.position.pixels >=
            _scrollController.position.maxScrollExtent - 200 &&
        !_isLoadingMore &&
        _hasMore) {
      _loadMore();
    }
  }

  Future<void> _loadClients() async {
    setState(() {
      _isLoading = true;
      _error = null;
      _currentPage = 1;
    });

    try {
      final clients = await _clientService.getClients(
        search: _searchController.text.isNotEmpty ? _searchController.text : null,
        page: 1,
      );
      if (!mounted) return;
      setState(() {
        _clients = clients;
        _isLoading = false;
        _hasMore = clients.length >= 20;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.message;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Failed to load clients';
        _isLoading = false;
      });
    }
  }

  Future<void> _loadMore() async {
    if (_isLoadingMore || !_hasMore) return;
    setState(() => _isLoadingMore = true);

    try {
      final clients = await _clientService.getClients(
        search: _searchController.text.isNotEmpty ? _searchController.text : null,
        page: _currentPage + 1,
      );
      if (!mounted) return;
      setState(() {
        _clients.addAll(clients);
        _currentPage++;
        _isLoadingMore = false;
        _hasMore = clients.length >= 20;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _isLoadingMore = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Clients', style: AppTextStyles.headlineSmall),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
            child: TextField(
              controller: _searchController,
              decoration: InputDecoration(
                hintText: 'Search clients...',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: _searchController.text.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () {
                          _searchController.clear();
                          _loadClients();
                        },
                      )
                    : null,
              ),
              onSubmitted: (_) => _loadClients(),
              onChanged: (value) => setState(() {}),
            ),
          ),
          Expanded(child: _buildList()),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () async {
          final result = await Navigator.of(context).push(
            MaterialPageRoute(builder: (_) => const ClientFormScreen()),
          );
          if (result == true) _loadClients();
        },
        child: const Icon(Icons.person_add),
      ),
    );
  }

  Widget _buildList() {
    if (_isLoading) {
      return const LoadingShimmer(itemCount: 6);
    }

    if (_error != null && _clients.isEmpty) {
      return EmptyState(
        icon: Icons.error_outline,
        title: 'Failed to load',
        message: _error,
        actionLabel: 'Retry',
        onAction: _loadClients,
      );
    }

    if (_clients.isEmpty) {
      return EmptyState(
        icon: Icons.people_outline,
        title: 'No clients yet',
        message: 'Add your first client to start invoicing',
        actionLabel: 'Add Client',
        onAction: () async {
          final result = await Navigator.of(context).push(
            MaterialPageRoute(builder: (_) => const ClientFormScreen()),
          );
          if (result == true) _loadClients();
        },
      );
    }

    return RefreshIndicator(
      onRefresh: _loadClients,
      child: ListView.builder(
        controller: _scrollController,
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.only(bottom: 80),
        itemCount: _clients.length + (_isLoadingMore ? 1 : 0),
        itemBuilder: (context, index) {
          if (index == _clients.length) {
            return const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            );
          }
          return ClientCard(
            client: _clients[index],
            onTap: () async {
              final result = await Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => ClientFormScreen(client: _clients[index]),
                ),
              );
              if (result == true) _loadClients();
            },
          );
        },
      ),
    );
  }
}
