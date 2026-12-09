import 'package:flutter/material.dart';

class WorkspaceMenuEntry {
  const WorkspaceMenuEntry({
    required this.value,
    required this.label,
    required this.icon,
  });

  final String value;
  final String label;
  final IconData icon;
}

class WorkspaceOverflowMenu extends StatelessWidget {
  const WorkspaceOverflowMenu({
    required this.entries,
    required this.onSelected,
    super.key,
  });

  final List<WorkspaceMenuEntry> entries;
  final ValueChanged<String> onSelected;

  @override
  Widget build(BuildContext context) {
    return PopupMenuButton<String>(
      tooltip: 'Open workspace menu',
      icon: const Icon(Icons.more_horiz),
      onSelected: onSelected,
      itemBuilder: (context) => [
        for (final entry in entries)
          PopupMenuItem<String>(
            value: entry.value,
            child: Row(
              children: [
                Icon(entry.icon),
                const SizedBox(width: 12),
                Text(entry.label),
              ],
            ),
          ),
      ],
    );
  }
}
